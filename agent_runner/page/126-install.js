/* --- F527: the run app installable: its service worker (web_push.SW_JS) registered on load, so Android Chrome offers
   Install and the Home Screen app opens full screen; Runner Home's own page has none ------------------------------- */
if(!HOME_PAGE&&'serviceWorker'in navigator)addEventListener('load',()=>navigator.serviceWorker.register(tq('sw.js')).catch(()=>{}));
