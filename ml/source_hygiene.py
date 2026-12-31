"""A23 exclusions. Seed assignments alone are unstable across manifest edits."""

# Verified against B53 and B56 pairs.jsonl files and the original RGBA pixel hashes.
BLOCKED = {
    2037: (
        "f0c3abb348daf11a",
        "ad3fc7f8a52563ef57905574405c4f986c789f214f6772b19c02bcc0f7af81b6",
    ),
    2038: (
        "70cda03d3facb77f",
        "256ec1860d7f5428ffcf4a824ca378d44d5b027dc800e5e6be549a474cdebb04",
    ),
    2294: (
        "d0b3e5d06a57cd34",
        "75857afee412894bfe28fe941ee686f3b5a5d5348d44bb5a7e5e37f4c6230e35",
    ),
    2312: (
        "cf12aa9cf437f455",
        "ced060f6e3db16de8d14fc214978ade630900ee9b1116f474673fea7b6800b23",
    ),
    2457: (
        "aa809e1068a563a0",
        "27a86fe0a3c39f28d26339c6f4b531847f523e362b65d2adacea9e1b747d824d",
    ),
}


def blocked_seeds(configured):
    if not isinstance(configured, (list, tuple)) or any(
        type(seed) is not int or seed < 0 for seed in configured
    ):
        raise ValueError("source_blacklist must be a list of nonnegative integer seeds")
    return frozenset(BLOCKED).union(configured)


def blacklisted(row, seeds=BLOCKED, *, seed=None, digest=None):
    """Check planned seeds before rendering and stable identities on archive reuse."""
    source_hash = digest or row.get("pixel_sha256", {}).get("source")
    return (
        seed in seeds
        or row.get("seed") in seeds
        or any(
            row.get("image_id") == image_id or source_hash == pixels
            for image_id, pixels in BLOCKED.values()
        )
    )


def check_source(row):
    if blacklisted(row):
        raise ValueError("source_blacklist: ineligible training source")
