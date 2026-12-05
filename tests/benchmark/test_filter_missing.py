import copy
import dataclasses

import pytest

from globus_sdk.testing import get_response_set
from globus_sdk.transport.representation_providers import RequestsRepresentationProvider

# we're going to build a tree-like data structure ("nodes" are dicts)
# we want each test to handle a workload that is sufficient so that small tests are less
# sensitive to noise, as described in terms of the "number of nodes"
MIN_WORKLOAD_SIZE = 1_000


@dataclasses.dataclass
class NestedEncodingParam:
    width: int
    depth: int

    @property
    def approx_node_count(self) -> int:
        if self.width == 1:
            return self.depth
        return self.width**self.depth

    @property
    def n_iterations(self) -> int:
        return max(1, MIN_WORKLOAD_SIZE // self.approx_node_count)

    def __str__(self) -> str:
        return f"{self.width}w-{self.depth}d-x{self.n_iterations}"


@pytest.mark.parametrize(
    "nesting",
    (
        # Note that the expected number of objects is roughly "WIDTH raised to DEPTH"
        # so relatively modest numbers like 5x10 = 5 to the 10th = 9.7 million.
        # Be careful to build wide-but-shallow or deep-but-narrow trees.
        NestedEncodingParam(1, 1),
        NestedEncodingParam(5, 1),
        NestedEncodingParam(1, 5),
        NestedEncodingParam(1, 1000),
        NestedEncodingParam(5, 5),
        NestedEncodingParam(10, 5),
    ),
    ids=str,
)
def test_deeply_nested_object_encoding(benchmark, nesting):
    data = {}
    for _ in range(nesting.depth):
        data = {
            # significant optimization: if we're building something really deep with
            # width=1 we don't need to deepcopy
            f"nested{i}": data if nesting.width == 1 else copy.deepcopy(data)
            for i in range(nesting.width)
        }

    provider = RequestsRepresentationProvider()
    method = "POST"
    url = "https://example.api.globus.org/foo"
    params = {}
    headers = {}

    n = nesting.n_iterations

    def _encode_n_times():
        for _ in range(n):
            provider.encode(method, url, params, data, headers)

    benchmark(_encode_n_times)


# Use known response objects as "typical" JSON blobs.
# These aren't a perfect representative sample, but they're more realistically similar
# to request data than fully synthetic object graphs.
@pytest.mark.parametrize(
    "response_lookup_path",
    (
        "auth.get_consents",
        "transfer.create_tunnel",
        "flows.get_run_logs",
    ),
)
def test_typical_object_encoding(benchmark, response_lookup_path):
    response_set = get_response_set(response_lookup_path)
    data = response_set.lookup("default").json

    provider = RequestsRepresentationProvider()
    method = "POST"
    url = "https://example.api.globus.org/foo"
    params = {}
    headers = {}

    benchmark(provider.encode, method, url, params, data, headers)
