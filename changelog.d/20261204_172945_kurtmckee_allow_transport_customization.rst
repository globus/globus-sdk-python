Added
-----

- ``GlobusApp`` and its subclasses now accept a ``transport`` keyword argument. (:pr:`NUMBER`)

  The transport is used by the clients which the app creates internally:
  the login client (when created from ``client_id``)
  and the client used to fetch consents.

  If no transport is given, the app creates one and shares it among those clients.
  An app instance only closes a transport it created.
