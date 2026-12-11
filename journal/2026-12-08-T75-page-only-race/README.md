# T75
The stop check read page, web.url and page.stop once right after the process ended; their cleanup can lag under load. Now it waits (until, 30s) for all three.

**Not verified**: the failure under load itself was not reproduced here; the suite passes alone.
