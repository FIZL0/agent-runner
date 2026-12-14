# C80b
web_snapshot, web_commands, web_upload, web_home are modules with their own imports; web re-exports them; PARTS/LATE_PARTS/exec removed. web_home reaches web.serve lazily. ui_themes_css moved to web_snapshot. Tests: _webpatch covers the new modules; patches of home_port/home_only/start_web/HOME_LOOK use WP; lab tools set web_urls page too.

**Not verified**: none
