# #0041 FotMob API tests cannot create pytest temp directories under the sandbox AppData temp path; six tests error during fixture setup before assertions run.

- 2026-11-01T05:20:44Z `issue`: FotMob API tests cannot create pytest temp directories under the sandbox AppData temp path; six tests error during fixture setup before assertions run. [tests/test_fotmob_api.py]
- 2026-11-01T05:20:48Z `attempt`: Ran tests with pytest default tmp_path; sandbox AppData temp root rejected creation of pytest-* directories, so feature assertions did not execute. [tests/test_fotmob_api.py] (failed)
- 2026-11-01T05:21:03Z `attempt`: Retried with --basetemp under .tmp, but pytest does not create a missing parent directory and fixture setup still failed before assertions. [tests/test_fotmob_api.py] (failed)
- 2026-11-01T05:22:44Z `attempt`: Ran the suite outside the sandbox with an explicit workspace basetemp; all 7 FotMob API tests passed. [tests/test_fotmob_api.py] (worked)
- 2026-11-01T05:22:48Z `fix`: Verified FotMob API tests with a writable workspace basetemp outside the sandbox: 7 passed. [tests/test_fotmob_api.py]
