from globus_sdk.testing import get_last_request, load_response
from tests.common import fast_json


def test_accept_invite(groups_manager, groups_client):
    meta = load_response(
        groups_client.batch_membership_action, case="accept_invite"
    ).metadata

    res = groups_manager.accept_invite(meta["group_id"], meta["identity_id"])
    assert res.http_status == 200
    assert res["accept"][0]["identity_id"] == meta["identity_id"]

    req = get_last_request()
    req_body = fast_json.loads(req.body)
    assert req_body == {"accept": [{"identity_id": meta["identity_id"]}]}
