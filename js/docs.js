/* Renders document lists from data/documents.json.
   Edit that file to add or change a document. Do not hard-code new files here. */
(function () {
  var CATEGORIES = {
    "new-to-auxair": "New to AuxAir",
    training: "Training & qualifications",
    forms: "Forms & currency",
    operations: "Operations & comms",
    events: "Events & briefings",
    policy: "Policy & reference",
    help: "FAQs & how-to"
  };

  var FLAG_LABELS = {
    "needs-update": ["Needs update", "badge-warn"],
    "generic-wow": ["Category page", "badge-info"],
    "sign-in": ["Sign-in required", "badge-sign"]
  };

  var root = document.body.getAttribute("data-root") || "";
  var mounts = document.querySelectorAll("[data-doc-mount]");
  var docLinks = document.querySelectorAll("[data-doc]");
  var embeds = document.querySelectorAll("[data-embed]");
  if (!mounts.length && !docLinks.length && !embeds.length) return;

  function el(tag, attrs) {
    var node = document.createElement(tag);
    if (attrs) {
      Object.keys(attrs).forEach(function (key) {
        var value = attrs[key];
        if (value == null || value === false) return;
        if (key === "class") node.className = value;
        else if (key === "text") node.textContent = value;
        else node.setAttribute(key, value);
      });
    }
    for (var i = 2; i < arguments.length; i++) {
      if (arguments[i]) node.appendChild(arguments[i]);
    }
    return node;
  }

  function safeHttp(url) {
    return typeof url === "string" && /^https:\/\//i.test(url);
  }

  function extLink(href, text) {
    var a = el("a", {
      href: href,
      class: "ext",
      target: "_blank",
      rel: "noopener noreferrer"
    });
    a.appendChild(document.createTextNode(text));
    a.appendChild(el("span", { class: "visually-hidden", text: " (opens in a new tab)" }));
    return a;
  }

  function formatDate(value) {
    if (!value) return "";
    var months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
    var full = /^(\d{4})-(\d{2})-(\d{2})$/.exec(value);
    if (full) {
      var m = Number(full[2]);
      var d = Number(full[3]);
      if (m >= 1 && m <= 12) return d + " " + months[m - 1] + " " + full[1];
    }
    var month = /^(\d{4})-(\d{2})$/.exec(value);
    if (month) {
      var mo = Number(month[2]);
      if (mo >= 1 && mo <= 12) return months[mo - 1] + " " + month[1];
    }
    if (/^\d{4}$/.test(value)) return value;
    return value;
  }

  function dateKey(doc) {
    var s = doc.date || "";
    if (/^\d{4}-\d{2}-\d{2}$/.test(s)) return s;
    if (/^\d{4}-\d{2}$/.test(s)) return s + "-00";
    if (/^\d{4}$/.test(s)) return s + "-00-00";
    return "";
  }

  function compareDocs(a, b) {
    var ka = dateKey(a);
    var kb = dateKey(b);
    if (ka !== kb) {
      if (!ka) return 1;
      if (!kb) return -1;
      return ka < kb ? 1 : -1;
    }
    return a.title.localeCompare(b.title);
  }

  function badges(doc) {
    var flags = doc.flags || [];
    var wrap = el("span", { class: "badges" });
    var any = false;
    flags.forEach(function (flag) {
      var spec = FLAG_LABELS[flag];
      if (!spec) return;
      any = true;
      wrap.appendChild(el("span", { class: "badge " + spec[1], text: spec[0] }));
    });
    return any ? wrap : null;
  }

  function categoryText(doc) {
    return (doc.categories || []).map(function (key) {
      return CATEGORIES[key] || key;
    }).join(", ");
  }

  function versionText(doc) {
    var date = formatDate(doc.date);
    var parts = [];
    if (doc.version) parts.push(doc.version);
    if (date) parts.push(date);
    return parts.join(" · ");
  }

  function renderNews(docs) {
    var list = el("ul", { class: "news" });
    docs.forEach(function (doc) {
      if (!safeHttp(doc.url)) return;
      var body = el("div");
      var title = el("div");
      title.appendChild(extLink(doc.url, doc.title));
      var badge = badges(doc);
      if (badge) title.appendChild(badge);
      body.appendChild(title);
      if (doc.note) body.appendChild(el("p", { class: "doc-note", text: doc.note }));
      var time = el("time", { text: formatDate(doc.date) || "Date not on file" });
      if (doc.date) time.setAttribute("datetime", doc.date);
      list.appendChild(el("li", null, time, body));
    });
    return list;
  }

  function renderTable(docs, caption) {
    var table = el("table", { class: "doc-table" });
    table.appendChild(el("caption", { text: caption || "Documents" }));
    var head = el("thead");
    var hr = el("tr");
    ["Document", "Category", "Date / version", "Type"].forEach(function (label) {
      hr.appendChild(el("th", { scope: "col", text: label }));
    });
    head.appendChild(hr);
    table.appendChild(head);
    var body = el("tbody");
    docs.forEach(function (doc) {
      if (!safeHttp(doc.url)) return;
      var titleCell = el("td", { "data-label": "Document" });
      titleCell.appendChild(extLink(doc.url, doc.title));
      var badge = badges(doc);
      if (badge) titleCell.appendChild(badge);
      if (doc.note) titleCell.appendChild(el("p", { class: "doc-note", text: doc.note }));
      body.appendChild(el(
        "tr",
        null,
        titleCell,
        el("td", { "data-label": "Category", text: categoryText(doc) }),
        el("td", { "data-label": "Date / version", text: versionText(doc) || "—" }),
        el("td", { "data-label": "Type", text: doc.type || "—" })
      ));
    });
    table.appendChild(body);
    return table;
  }

  function showError(message) {
    mounts.forEach(function (mount) {
      mount.innerHTML = "";
      mount.appendChild(el("p", { class: "load-error", text: message }));
    });
  }

  function applyLinks(byId) {
    docLinks.forEach(function (node) {
      var doc = byId[node.getAttribute("data-doc")];
      if (doc && safeHttp(doc.url)) node.setAttribute("href", doc.url);
    });
    embeds.forEach(function (frame) {
      var doc = byId[frame.getAttribute("data-embed")];
      if (doc && safeHttp(doc.embed)) frame.setAttribute("src", doc.embed);
    });
  }

  function selectDocs(all, mount) {
    var list = all.slice();
    var category = mount.getAttribute("data-category");
    if (category) {
      list = list.filter(function (doc) {
        return (doc.categories || []).indexOf(category) !== -1;
      });
    }
    if (mount.getAttribute("data-featured") === "true") {
      list = list.filter(function (doc) { return doc.featured === true; });
    }
    var query = (mount.getAttribute("data-query") || "").trim().toLowerCase();
    if (query) {
      list = list.filter(function (doc) { return haystack(doc).indexOf(query) !== -1; });
    }
    list.sort(compareDocs);
    var limit = Number(mount.getAttribute("data-limit") || "0");
    if (limit > 0) list = list.slice(0, limit);
    return list;
  }

  function haystack(doc) {
    return [
      doc.title,
      doc.version,
      doc.date,
      doc.type,
      doc.note,
      doc.id,
      categoryText(doc)
    ].join(" ").toLowerCase();
  }

  function drawMount(mount, all) {
    var docs = selectDocs(all, mount);
    mount.innerHTML = "";
    if (!docs.length) {
      mount.appendChild(el("p", { class: "empty", text: "No documents match." }));
      return;
    }
    if (mount.getAttribute("data-layout") === "news") {
      mount.appendChild(renderNews(docs));
    } else {
      mount.appendChild(renderTable(docs, mount.getAttribute("data-caption")));
    }
  }

  function initLibrary(all) {
    var search = document.getElementById("library-q");
    var filters = document.getElementById("library-filters");
    var count = document.getElementById("library-count");
    var mount = document.querySelector("[data-doc-mount][data-layout='table'][data-library='true']");
    if (!search || !filters || !mount) return;

    var params = new URLSearchParams(window.location.search);
    var active = params.get("category") || "all";
    if (active !== "all" && !CATEGORIES[active]) active = "all";
    search.value = params.get("q") || "";

    var keys = ["all"].concat(Object.keys(CATEGORIES).filter(function (key) {
      return all.some(function (doc) { return (doc.categories || []).indexOf(key) !== -1; });
    }));

    keys.forEach(function (key) {
      var button = el("button", {
        type: "button",
        text: key === "all" ? "All" : CATEGORIES[key],
        "data-cat": key
      });
      button.addEventListener("click", function () {
        active = key;
        syncPressed();
        update();
      });
      filters.appendChild(button);
    });

    function syncPressed() {
      filters.querySelectorAll("button").forEach(function (button) {
        button.setAttribute("aria-pressed", button.getAttribute("data-cat") === active ? "true" : "false");
      });
    }

    function update() {
      var q = search.value.trim();
      mount.setAttribute("data-query", q);
      if (active === "all") mount.removeAttribute("data-category");
      else mount.setAttribute("data-category", active);
      var shown = selectDocs(all, mount);
      drawMount(mount, all);
      if (count) {
        count.textContent = "Showing " + shown.length + " of " + all.length + " documents.";
      }
      var url = new URL(window.location.href);
      if (q) url.searchParams.set("q", q);
      else url.searchParams.delete("q");
      if (active !== "all") url.searchParams.set("category", active);
      else url.searchParams.delete("category");
      window.history.replaceState(null, "", url);
    }

    var form = document.getElementById("library-form");
    if (form) {
      form.addEventListener("submit", function (event) {
        event.preventDefault();
        update();
      });
    }
    search.addEventListener("input", update);
    syncPressed();
    update();
    return true;
  }

  fetch(root + "data/documents.json")
    .then(function (response) {
      if (!response.ok) throw new Error("HTTP " + response.status);
      return response.json();
    })
    .then(function (data) {
      var docs = data && data.documents;
      if (!Array.isArray(docs)) throw new Error("documents.json has no documents array");
      var byId = {};
      docs.forEach(function (doc) { byId[doc.id] = doc; });
      applyLinks(byId);
      var library = initLibrary(docs);
      mounts.forEach(function (mount) {
        if (library && mount.getAttribute("data-library") === "true") return;
        drawMount(mount, docs);
      });
    })
    .catch(function () {
      showError("The document list could not be loaded. Use a local web server (see the README). Opening the HTML file directly blocks the browser from reading data/documents.json.");
    });
})();
