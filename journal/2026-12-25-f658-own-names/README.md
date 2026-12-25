# F658: own DNS names counted as this machine

Answer taken: a setting listing extra DNS names. Added `own_names` to Home's registry (home.json, normalised lower-case,
no trailing dot); `trust._own_name` now accepts those names, so the page's requests (passkey sign-in, keyless use) at
a person's own DNS name count as the page itself. Origin must still match the host. Test: tests/test_own_names.py.
Documented in docs/REFERENCE.md (trusted networks section). No CLI or page field to edit the list (hand-edit home.json).

**Not verified**: a real passkey prompt in a browser at a custom DNS name: this machine has no such DNS name or
passkey device; passkeys are also switched off (PASSKEYS_ON = False, F729a).
