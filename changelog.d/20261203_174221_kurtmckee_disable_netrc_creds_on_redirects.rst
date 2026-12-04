Fixed
-----

- Prevent ``~/.netrc`` credentials from overriding ``Authorization`` headers. (:pr:`NUMBER`)

  This could only happen if a request was redirected
  and if ``~/.netrc`` had credentials that matched the host being redirected to
  (or if default credentials were configured in the file).
  This behavior is now disabled.
