Changed
-------

- ``LocalServerLoginFlowManager`` now waits 15 minutes for a login to complete
  on all platforms. Previously, Linux and macOS waited for 1 hour. (:pr:`NUMBER`)

Fixed
-----

- ``LocalServerLoginFlowManager`` on Windows no longer waits forever
  if a login is never completed.
  It now raises ``LocalServerLoginError`` after the timeout,
  as it does on other platforms. (:pr:`NUMBER`)
