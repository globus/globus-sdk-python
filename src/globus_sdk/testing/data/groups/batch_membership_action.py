from globus_sdk.testing.models import RegisteredResponse, ResponseSet

from ._common import GROUP_ID, USER_ID

RESPONSES = ResponseSet(
    metadata={"group_id": GROUP_ID, "identity_id": USER_ID},
    accept_invite=RegisteredResponse(
        service="groups",
        path=f"/v2/groups/{GROUP_ID}",
        method="POST",
        json={
            "accept": [
                {
                    "group_id": GROUP_ID,
                    "identity_id": USER_ID,
                    "username": "claptrap@globus.org",
                    "role": "member",
                    "status": "active",
                    "status_reason": None,
                    "invite_email_address": "claptrap@globus.org",
                    "invite_time": "2025-01-14T18:31:12.000000+00:00",
                    "updated": "2025-01-15T09:02:47.000000+00:00",
                    "membership_fields": {},
                }
            ]
        },
    ),
    decline_invite=RegisteredResponse(
        service="groups",
        path=f"/v2/groups/{GROUP_ID}",
        method="POST",
        json={
            "decline": [
                {
                    "group_id": GROUP_ID,
                    "identity_id": USER_ID,
                    "username": "claptrap@globus.org",
                    "role": "member",
                    "status": "declined",
                    "status_reason": None,
                    "invite_email_address": "claptrap@globus.org",
                    "invite_time": "2025-01-14T18:31:12.000000+00:00",
                    "updated": "2025-01-15T09:02:47.000000+00:00",
                    "membership_fields": {},
                }
            ]
        },
    ),
)
