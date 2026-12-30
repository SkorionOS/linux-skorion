from pathlib import Path
import hashlib
import shlex
import subprocess
import unittest


ROOT = Path(__file__).resolve().parents[1]


class PkgbuildContractTests(unittest.TestCase):
    def test_private_amd_color_macro_is_exported(self):
        result = subprocess.run(
            ["bash", "-c", 'source "$1"; printenv KCFLAGS', "check", str(ROOT / "linux" / "PKGBUILD")],
            capture_output=True, text=True, check=True,
        )
        flags = shlex.split(result.stdout.strip())
        self.assertIn("-DAMD_PRIVATE_COLOR", flags)
        self.assertNotIn("-UAMD_PRIVATE_COLOR", flags)

    def test_claw_a8_mic_backport_is_pinned_and_scoped(self):
        name = '0013-ASoC-amd-acp-config-Add-DMI-override-for-MSI-Claw-A8-BZ2EM.patch'
        result = subprocess.run(
            ['bash', '-c', 'source "$1"; printf "%s\\n" "${source[@]}" "${sha256sums[@]}"',
             'check', str(ROOT / 'linux' / 'PKGBUILD')],
            capture_output=True, text=True, check=True,
        )
        values = result.stdout.splitlines()
        self.assertEqual(len(values) % 2, 0)
        sources, sums = values[:len(values)//2], values[len(values)//2:]
        self.assertEqual(sources.count(name), 1)
        patch = (ROOT / 'linux' / name).read_bytes()
        self.assertEqual(sums[sources.index(name)], hashlib.sha256(patch).hexdigest())
        text = patch.decode()
        self.assertIn('From 06782353e43de6d9e1d1157dfc3069401e0cde35', text)
        self.assertEqual(text.count('diff --git '), 1)
        self.assertIn('diff --git a/sound/soc/amd/acp-config.c b/sound/soc/amd/acp-config.c', text)
        self.assertIn(' \t\t\tDMI_MATCH(DMI_BOARD_NAME, "RC74XA"),', text)
        added = [line[1:].strip() for line in text.splitlines() if line.startswith('+') and not line.startswith('+++')]
        self.assertEqual([line for line in added if 'DMI_MATCH(' in line], [
            'DMI_MATCH(DMI_BOARD_VENDOR, "Micro-Star International Co., Ltd."),',
            'DMI_MATCH(DMI_PRODUCT_NAME, "Claw A8 BZ2EM"),',
        ])
        self.assertFalse(any(line.startswith('-') and not line.startswith('---')
                             for line in text.splitlines()))

    def test_fragment_preserves_module_versioning_and_both_cjk_fonts(self):
        fragment = (ROOT / "linux" / "config-sk").read_text().splitlines()
        for setting in (
            "CONFIG_MODVERSIONS=y", "CONFIG_GENKSYMS=y",
            "CONFIG_BASIC_MODVERSIONS=y", "CONFIG_FONT_CJK_16x16=y",
            "CONFIG_FONT_CJK_32x32=y",
        ):
            self.assertIn(setting, fragment)


if __name__ == "__main__":
    unittest.main()
