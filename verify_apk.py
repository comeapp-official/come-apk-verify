#!/usr/bin/env python3
"""CLI wrapper delegating to the installable come_apk_verify package."""

from come_apk_verify import (  # noqa: F401
    DEFAULT_MANIFEST,
    build_parser,
    compute_sha256,
    format_release_list,
    inspect_apk_structure,
    load_manifest,
    main,
    verify_file,
)

if __name__ == "__main__":
    raise SystemExit(main())
