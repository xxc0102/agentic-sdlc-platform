(function () {
  const protectFromBrowserTranslation = () => {
    document.documentElement.setAttribute("translate", "no");
    document.documentElement.setAttribute("lang", "zh-CN");
    document.documentElement.classList.add("notranslate");
    document.body?.setAttribute("translate", "no");
    document.body?.classList.add("notranslate");

    if (!document.querySelector('meta[name="google"][content="notranslate"]')) {
      const meta = document.createElement("meta");
      meta.name = "google";
      meta.content = "notranslate";
      document.head.appendChild(meta);
    }
  };

  protectFromBrowserTranslation();
  window.addEventListener("DOMContentLoaded", protectFromBrowserTranslation);
})();
