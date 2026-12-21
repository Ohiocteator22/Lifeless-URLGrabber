# tests/test_profiles.py
from urlgrab.profiles import (
    DEFAULT_PROFILES,
    get_profile_by_name,
    load_profiles,
    resolve_output_dir,
    EMPTY_PROFILE,
)


class TestGetProfileByName:
    def test_found(self):
        p = get_profile_by_name(DEFAULT_PROFILES, "Music")
        assert p and p["audio_only"] is True

    def test_missing(self):
        assert get_profile_by_name(DEFAULT_PROFILES, "Nope") is None


class TestResolveOutputDir:
    def test_empty_uses_current(self, tmp_path):
        out = resolve_output_dir(EMPTY_PROFILE, str(tmp_path))
        assert out == str(tmp_path)

    def test_none_profile(self, tmp_path):
        assert resolve_output_dir(None, str(tmp_path)) == str(tmp_path)

    def test_relative_subfolder(self, tmp_path):
        profile = {"output_folder": "Music"}
        out = resolve_output_dir(profile, str(tmp_path))
        assert out == str(tmp_path / "Music")
        assert (tmp_path / "Music").is_dir()

    def test_absolute(self, tmp_path):
        target = tmp_path / "elsewhere"
        profile = {"output_folder": str(target)}
        out = resolve_output_dir(profile, str(tmp_path))
        assert out == str(target)
        assert target.is_dir()

    def test_unwritable_falls_back(self, tmp_path):
        # a path under a *file* cannot be created -> falls back
        blocker = tmp_path / "blocker"
        blocker.write_text("x")
        profile = {"output_folder": str(blocker / "sub" / "sub")}
        out = resolve_output_dir(profile, str(tmp_path))
        assert out == str(tmp_path)


class TestLoadProfiles:
    def test_load_defaults_when_missing(self, tmp_path, monkeypatch):
        import urlgrab.profiles as pm
        monkeypatch.setattr(pm, "PROFILES_FILE", str(tmp_path / "profiles.json"))
        profiles = load_profiles()
        assert len(profiles) == len(DEFAULT_PROFILES)
        assert (tmp_path / "profiles.json").exists()

    def test_load_from_disk(self, tmp_path, monkeypatch):
        import json
        import urlgrab.profiles as pm
        f = tmp_path / "profiles.json"
        f.write_text(json.dumps([{"name": "Custom1", "max_height": 480}]))
        monkeypatch.setattr(pm, "PROFILES_FILE", str(f))
        profiles = load_profiles()
        assert profiles[0]["name"] == "Custom1"
