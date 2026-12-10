# SPDX-FileCopyrightText: 2026 udisplayer contributors
# SPDX-License-Identifier: MIT
"""Ensure third-party AVS patches are retrieved rather than vendored."""

from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class AVSSourceSplitTests(unittest.TestCase):
    def test_public_source_contains_only_downstream_davs2_patch(self):
        files = sorted((ROOT / "tools/avs/patches/davs2").glob("*.patch"))
        self.assertEqual([p.name for p in files], ["main10-udisplayer.patch"])
        downstream = files[0].read_text(encoding="utf-8")
        self.assertNotIn("intrinsic_inter_pred_avx2.cc", downstream)
        self.assertNotIn("diff --git a/source/common/mc.cc", downstream)
        self.assertIn("diff --git a/source/common/sao.cc", downstream)
        self.assertIn("diff --git a/source/common/header.cc", downstream)

    def test_third_party_pins_and_build_order(self):
        manifest = (ROOT / "tools/avs/manifests/davs2-upstream-patches.sha256").read_text()
        build = (ROOT / "tools/avs/scripts/build-davs2-10bit.sh").read_text()
        for number in ("0001-", "0012-", "0013-"):
            self.assertIn(number, manifest)
            self.assertIn(number, build)
        self.assertIn("--unidiff-zero", build)
        self.assertIn("NILAODA_COMMIT", build)
        self.assertNotIn("main10-experimental.patch", build)

    def test_ffmpeg_uses_pinned_unpatched_upstream(self):
        avs = ROOT / "tools/avs"
        manifest = (avs / "manifests/sources.env").read_text()
        build = (avs / "scripts/build-ffmpeg.sh").read_text()
        self.assertRegex(manifest, r"(?m)^FFMPEG_COMMIT=[0-9a-f]{40}$")
        self.assertIn('fetch -q --depth=1 origin "$FFMPEG_COMMIT"', build)
        self.assertIn("checkout -q --detach FETCH_HEAD", build)
        for retired in ("git apply", "LIBCAVS_", "extract_awq_models", "cavs_awq_models.inc"):
            self.assertNotIn(retired, build)
        self.assertNotIn("LIBCAVS_", manifest)
        self.assertFalse(list((avs / "patches/ffmpeg").glob("*.patch")))
        self.assertIn("--enable-libdavs2", build)


if __name__ == "__main__":
    unittest.main()
