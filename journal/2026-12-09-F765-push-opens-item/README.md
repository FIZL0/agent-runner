# F765 A push opens its Needs you item

Found the path already mostly worked: Home's push sends url `p/KEY/` and hash `need-ID`; the service worker opens or navigates to scope+url+hash; the page's `placeOf` turns `#need-ID` into the Needs you view with that item open (F150, `needGo`), also on `hashchange`.

Changed:
- push payloads now carry the item id (`need`) and, from Home, the project key (`project`).
- notification tag is url+hash, so the same item id in two projects no longer replaces one notification with the other.
- tests: payload fields; a node harness runs the real service worker click handler (app closed -> openWindow, app on another project -> navigate) and the page's `placeOf` on the resulting hash.

**Not verified**
- A real tap on an iPhone push: needs the phone, a subscribed home screen app and a real push service; the harness runs the same JS with fake `clients`.
