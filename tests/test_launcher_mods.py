# SPDX-License-Identifier: GPL-2.0-or-later
"""launcher/mods.py against the real mods/<mod>/mod.conf files of the
cdj-850-mods checkout ($CDJ_MODS or ../cdj-850-mods; the tests that need it skip
without one), and the resolver that finds it: parsing, the registry
default, the cdj.conf key a knob is saved under, and apply()'s precedence
(a caller's own environment beats cdj.conf beats the registry default)."""

import os
import sys

import pytest

EMU = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if EMU not in sys.path:
    sys.path.insert(0, EMU)

from launcher import mods  # noqa: E402
from launcher.layout import Layout, find_mods  # noqa: E402

needs_mods = pytest.mark.skipif(Layout().mods_dir is None, reason="(needs CDJ_MODS)")


def make_checkout(tmp_path, name="cdj-850-mods"):
    root = tmp_path / name
    (root / "mods").mkdir(parents=True)
    return str(root)


def test_cdj_mods_names_the_checkout(tmp_path, monkeypatch):
    root = make_checkout(tmp_path, "elsewhere")
    monkeypatch.setenv("CDJ_MODS", root)
    assert find_mods(str(tmp_path / "emu")) == root


def test_a_cdj_mods_without_mods_means_none_not_the_sibling(tmp_path, monkeypatch):
    make_checkout(tmp_path)
    monkeypatch.setenv("CDJ_MODS", str(tmp_path / "nowhere"))
    assert find_mods(str(tmp_path / "emu")) is None


def test_the_sibling_checkout_is_found(tmp_path, monkeypatch):
    monkeypatch.delenv("CDJ_MODS", raising=False)
    root = make_checkout(tmp_path)
    assert find_mods(str(tmp_path / "emu")) == root
    (tmp_path / "emu").mkdir()
    assert find_mods(str(tmp_path / "emu")) == root


def test_no_checkout_is_none(tmp_path, monkeypatch):
    monkeypatch.delenv("CDJ_MODS", raising=False)
    assert find_mods(str(tmp_path / "emu")) is None


def test_without_mods_the_registry_is_empty_and_patching_says_why(tmp_path, monkeypatch):
    monkeypatch.setenv("CDJ_MODS", str(tmp_path / "nowhere"))
    assert mods.load(Layout(), "cdj850") == []
    with pytest.raises(SystemExit) as e:
        mods.need(Layout(), "the selected mods")
    assert "cdj-850-mods" in str(e.value) and "CDJ_MODS" in str(e.value)


@needs_mods
def test_loads_the_registry():
    m = mods.load(Layout(), "cdj850")
    assert {"dsp_probe", "tempo_wide"} <= {x.key for x in m}
    assert all(x.env.startswith("CDJ_") for x in m)


def test_conf_key_prefixes_a_bare_env_name():
    assert mods.conf_key("CDJ_MAIN_DSPPROBE") == "CDJ_MAIN_DSPPROBE"
    assert mods.conf_key("SOMETHING") == "CDJ_SOMETHING"


@needs_mods
def test_default_is_the_registrys_own_on_value():
    m = mods.load(Layout(), "cdj850")
    assert mods.default(m, "CDJ_MAIN_DSPPROBE") == "0"
    assert mods.default(m, "CDJ_NO_SUCH_KNOB") == ""


@needs_mods
def test_apply_falls_back_to_the_registry_default_when_conf_has_nothing():
    m = mods.load(Layout(), "cdj850")
    env = {}
    mods.apply(m, {}, env)
    assert env["CDJ_MAIN_DSPPROBE"] == "0"
    assert env["CDJ_MAIN_TEMPOWIDE"] == "0"


@needs_mods
def test_apply_takes_cdj_confs_saved_choice():
    m = mods.load(Layout(), "cdj850")
    env = {}
    mods.apply(m, {"CDJ_MAIN_DSPPROBE": "1"}, env)
    assert env["CDJ_MAIN_DSPPROBE"] == "1"


@needs_mods
def test_apply_leaves_a_callers_own_env_alone():
    m = mods.load(Layout(), "cdj850")
    env = {"CDJ_MAIN_DSPPROBE": "1"}
    mods.apply(m, {"CDJ_MAIN_DSPPROBE": "0"}, env)
    assert env["CDJ_MAIN_DSPPROBE"] == "1"
