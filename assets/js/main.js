(function () {
  "use strict";
  var doc = document.documentElement;
  doc.classList.remove("no-js");
  var reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* ---------- Header: scrolled state + mobile menu ---------- */
  var header = document.querySelector(".site-header");
  function onScroll() {
    if (header) header.classList.toggle("is-scrolled", window.scrollY > 24);
  }
  onScroll();
  window.addEventListener("scroll", onScroll, { passive: true });

  var toggle = document.querySelector(".nav-toggle");
  if (toggle) {
    toggle.addEventListener("click", function () {
      var open = document.body.classList.toggle("nav-open");
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
      toggle.setAttribute("aria-label", open ? "Close menu" : "Open menu");
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && document.body.classList.contains("nav-open")) toggle.click();
    });
    document.querySelectorAll(".nav-links a").forEach(function (a) {
      a.addEventListener("click", function () {
        if (document.body.classList.contains("nav-open")) toggle.click();
      });
    });
  }

  /* ---------- Page navigation progress bar ---------- */
  var bar = document.createElement("div");
  bar.className = "page-progress";
  bar.setAttribute("aria-hidden", "true");
  document.body.appendChild(bar);
  document.addEventListener("click", function (e) {
    var a = e.target.closest && e.target.closest("a[href]");
    if (!a || e.defaultPrevented || e.metaKey || e.ctrlKey || e.shiftKey || e.button !== 0) return;
    var href = a.getAttribute("href");
    if (!href || href.charAt(0) === "#" || a.target === "_blank" || /^(mailto:|tel:|https?:)/i.test(href)) return;
    if (a.pathname === location.pathname && a.hash) return;
    bar.classList.add("is-active");
  });
  window.addEventListener("pageshow", function () { bar.classList.remove("is-active"); });

  /* ---------- Reveal on scroll ---------- */
  var reveals = document.querySelectorAll(".reveal");
  if ("IntersectionObserver" in window && !reduceMotion) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (en.isIntersecting) { en.target.classList.add("is-visible"); io.unobserve(en.target); }
      });
    }, { rootMargin: "0px 0px -8% 0px", threshold: 0.08 });
    reveals.forEach(function (el) { io.observe(el); });
    // Safety net: anything already scrolled past (fast scroll, anchor jump, End key) is revealed too.
    var sweep = function () {
      var limit = window.innerHeight * 0.95;
      reveals.forEach(function (el) {
        if (!el.classList.contains("is-visible") && el.getBoundingClientRect().top < limit) {
          el.classList.add("is-visible"); io.unobserve(el);
        }
      });
    };
    var sweepQueued = false;
    window.addEventListener("scroll", function () {
      if (sweepQueued) return;
      sweepQueued = true;
      setTimeout(function () { sweepQueued = false; sweep(); }, 150);
    }, { passive: true });
    window.addEventListener("load", sweep);
  } else {
    reveals.forEach(function (el) { el.classList.add("is-visible"); });
  }

  /* ---------- Count-up statistics ---------- */
  var counters = document.querySelectorAll("[data-count]");
  function runCounter(el) {
    var end = parseInt(el.getAttribute("data-count"), 10);
    var suffix = el.getAttribute("data-suffix") || "";
    if (reduceMotion) { el.textContent = end + suffix; return; }
    var start = null, dur = 1400;
    function step(t) {
      if (!start) start = t;
      var p = Math.min((t - start) / dur, 1);
      var eased = 1 - Math.pow(1 - p, 3);
      el.textContent = Math.round(end * eased) + (p === 1 ? suffix : "");
      if (p < 1) requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
  }
  if ("IntersectionObserver" in window) {
    var cio = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (en.isIntersecting) { runCounter(en.target); cio.unobserve(en.target); }
      });
    }, { threshold: 0.4 });
    counters.forEach(function (el) { cio.observe(el); });
  }

  /* ---------- Toasts ---------- */
  var toastWrap = document.createElement("div");
  toastWrap.className = "toasts";
  toastWrap.setAttribute("role", "status");
  toastWrap.setAttribute("aria-live", "polite");
  document.body.appendChild(toastWrap);
  function toast(type, message, ms) {
    var t = document.createElement("div");
    t.className = "toast toast--" + type;
    var icon = type === "success" ? "✓" : type === "error" ? "!" : "i";
    t.innerHTML = '<span class="toast__icon" aria-hidden="true">' + icon + '</span><span class="toast__msg"></span><button class="toast__close" type="button" aria-label="Dismiss">×</button>';
    t.querySelector(".toast__msg").textContent = message;
    function close() { t.classList.add("is-leaving"); setTimeout(function () { t.remove(); }, 250); }
    t.querySelector(".toast__close").addEventListener("click", close);
    toastWrap.appendChild(t);
    setTimeout(close, ms || (type === "error" ? 6500 : 5500));
  }
  window.vvonToast = toast;

  /* ---------- Enquiry forms ---------- */
  var cfg = window.VVON_CONFIG || {};
  var rules = {
    name: function (v, label) {
      if (!v) return "Please enter your " + label.toLowerCase() + ".";
      if (v.length < 2) return label + " must be at least 2 characters.";
      if (!/^[\p{L} .'-]+$/u.test(v)) return label + " can only contain letters, spaces and . ' -";
      return "";
    },
    phone: function (v) {
      if (!v) return "Please enter your phone number.";
      var d = v.replace(/[\s()+-]/g, "");
      if (d.length === 12 && d.indexOf("91") === 0) d = d.slice(2);       // +91 country code
      else if (d.length === 11 && d.charAt(0) === "0") d = d.slice(1);    // leading trunk 0
      if (!/^[6-9]\d{9}$/.test(d)) return "Enter a valid 10-digit mobile number, e.g. 98765 43210.";
      return "";
    },
    email: function (v, label, required) {
      if (!v) return required ? "Please enter your email address." : "";
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(v)) return "Enter a valid email address, e.g. name@example.com.";
      return "";
    }
  };

  function fieldError(field, msg) {
    var wrap = field.closest(".field");
    var out = wrap && wrap.querySelector(".field__error");
    if (wrap) wrap.classList.toggle("has-error", !!msg);
    field.setAttribute("aria-invalid", msg ? "true" : "false");
    if (out) out.textContent = msg || "";
  }

  function validateField(field) {
    var rule = field.getAttribute("data-rule");
    if (!rule || !rules[rule]) return "";
    var label = field.getAttribute("data-label") || field.name;
    var msg = rules[rule](field.value.trim(), label, field.required);
    fieldError(field, msg);
    return msg;
  }

  document.querySelectorAll("form[data-enquiry]").forEach(function (form) {
    var fields = Array.prototype.slice.call(form.querySelectorAll("[data-rule]"));
    fields.forEach(function (f) {
      f.addEventListener("blur", function () { if (f.value.trim()) validateField(f); });
      f.addEventListener("input", function () {
        if (f.closest(".field").classList.contains("has-error")) validateField(f);
      });
    });

    form.addEventListener("submit", function (e) {
      e.preventDefault();
      if (form.querySelector(".hp") && form.querySelector(".hp").value) return; // spam trap
      var errors = [];
      fields.forEach(function (f) { var m = validateField(f); if (m) errors.push({ f: f, m: m }); });
      if (errors.length) {
        errors[0].f.focus();
        toast("error", errors.length === 1 ? errors[0].m : "Please fix " + errors.length + " fields: " + errors.map(function (x) { return x.f.getAttribute("data-label"); }).join(", ") + ".");
        return;
      }

      var btn = form.querySelector('button[type="submit"]');
      var label = btn.innerHTML;
      btn.disabled = true;
      btn.classList.add("is-busy");
      btn.setAttribute("aria-busy", "true");
      btn.innerHTML = '<span class="spinner" aria-hidden="true"></span> Sending…';

      var data = {};
      new FormData(form).forEach(function (v, k) { if (k !== "company_website") data[k] = String(v).trim(); });
      data.form = form.getAttribute("data-enquiry");
      data.page = location.pathname;

      function done() {
        btn.disabled = false;
        btn.classList.remove("is-busy");
        btn.removeAttribute("aria-busy");
        btn.innerHTML = label;
      }

      if (cfg.formEndpoint) {
        var payload = Object.assign({}, cfg.formExtra || {}, data);
        fetch(cfg.formEndpoint, {
          method: "POST",
          headers: { "Content-Type": "application/json", Accept: "application/json" },
          body: JSON.stringify(payload)
        }).then(function (r) {
          if (!r.ok) throw new Error("HTTP " + r.status);
          form.reset();
          fields.forEach(function (f) { fieldError(f, ""); });
          toast("success", "Thank you, " + (data.first_name || "there") + "! Your enquiry has been sent. Our team will get back to you shortly.");
        }).catch(function () {
          toast("error", "We couldn't send your enquiry just now. Please try again, or call us on +91 95142 51222 or +91 80988 22220.");
        }).then(done);
      } else {
        var lines = [
          "Name: " + [data.first_name, data.last_name].filter(Boolean).join(" "),
          "Phone: " + data.phone,
          data.email ? "Email: " + data.email : "",
          data.project_type ? "Project type: " + data.project_type : "",
          data.message ? "\nMessage:\n" + data.message : ""
        ].filter(Boolean).join("\n");
        var subject = data.form === "quote" ? "Quote request from the VVON website" : "Enquiry from the VVON website";
        setTimeout(function () {
          window.location.href = "mailto:" + (cfg.fallbackEmail || "vvondm@gmail.com") +
            "?subject=" + encodeURIComponent(subject) + "&body=" + encodeURIComponent(lines);
          toast("success", "Details checked. Your email app is opening with the enquiry filled in. Press send to reach our team.", 7000);
          done();
        }, 500);
      }
    });
  });

  /* ---------- Footer year ---------- */
  document.querySelectorAll("[data-year]").forEach(function (el) { el.textContent = new Date().getFullYear(); });
})();
