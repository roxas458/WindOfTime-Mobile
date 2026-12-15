# Android build fixes

Run 49565368994 passed tooling tests and SDK installation, then failed while compiling GameSpy nonport.c because Android Bionic does not implement pthread_cancel.

The revision-locked GameSpy delta keeps Android workers joinable and joins on cancellation/cleanup before the DNS handle can be freed. Android DNS completion uses release/acquire atomic operations. Linux code remains unchanged. Cancellation now waits for the DNS worker (potentially blocking until DNS returns); online GameSpy behavior is not validated. This is a compatibility fix, not a fully tested thread-lifecycle redesign. No external source history or assets are imported.

A new CI run must verify compilation.
