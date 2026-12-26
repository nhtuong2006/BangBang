"""Kiểm tra bằng số các file trong sounds/: không vỡ tiếng, độ to cân nhau, nhạc nối đầu cuối êm."""
import os
import random
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import make_sounds as maker

FILES = [(name, f"{name}_{i + 1}.wav" if versions > 1 else f"{name}.wav")
         for name, (_, versions, _) in maker.SOUNDS.items() for i in range(versions)]
SOUNDS = {file: maker.read(os.path.join(maker.FOLDER, file)) for _, file in FILES}
SHOTS = ["shot_player", "shot_tank", "shot_sniper", "shot_homing", "shot_spread", "shot_boss"]


def test_folder_holds_exactly_the_declared_files():
    assert sorted(os.listdir(maker.FOLDER)) == sorted(file for _, file in FILES)


@pytest.mark.parametrize("name, file", FILES)
def test_no_clipping_and_declared_loudness(name, file):
    sound = SOUNDS[file]
    assert 0.1 < max(map(abs, sound)) < 0.9
    assert maker.loudness(sound) == pytest.approx(maker.SOUNDS[name][2], rel=0.05)


@pytest.mark.parametrize("name, file", [f for f in FILES if not f[0].startswith("music")])
def test_effects_start_and_end_in_silence(name, file):
    sound = SOUNDS[file]
    assert abs(sound[0]) < 0.03 and abs(sound[-1]) < 0.03


@pytest.mark.parametrize("file", ["music_menu.wav", "music_battle.wav", "music_boss.wav"])
def test_music_loops_without_a_click(file):
    sound = SOUNDS[file]
    # Quanh chỗ nối, bước nhảy giữa hai mẫu không được gắt hơn những bước vốn có trong bài
    steps = sorted(abs(b - a) for a, b in zip(sound, sound[1:]))
    seam = sound[-50:] + sound[:50]
    assert max(abs(b - a) for a, b in zip(seam, seam[1:])) <= steps[int(len(steps) * 0.9995)]
    assert abs(sound[0] - sound[-1]) < 0.03
    # Không có khoảng lặng ở đầu hoặc cuối bài
    level = lambda part: (sum(v * v for v in part) / len(part)) ** 0.5
    assert level(sound[-22050:] + sound[:22050]) > 0.3 * level(sound)


def test_effects_are_close_in_loudness():
    levels = [target for name, (_, _, target) in maker.SOUNDS.items() if name.startswith(("shot", "hit", "hurt", "explosion", "dash", "shield", "pickup"))]
    assert max(levels) / min(levels) < 2.5


def brightness(sound):
    """Tần số trung bình thô: đếm số lần đổi dấu."""
    loud = sound[:int(maker.RATE * 0.12)]
    return sum(a * b < 0 for a, b in zip(loud, loud[1:])) / len(loud) * maker.RATE / 2


def test_shots_differ_in_pitch_or_length():
    traits = {name: (brightness(SOUNDS[f"{name}_1.wav"]), len(SOUNDS[f"{name}_1.wav"])) for name in SHOTS}
    for i, a in enumerate(SHOTS):
        for b in SHOTS[i + 1:]:
            ratios = [max(x, y) / min(x, y) for x, y in zip(traits[a], traits[b])]
            assert max(ratios) > 1.2, (a, b, traits[a], traits[b])


def test_generator_is_repeatable():
    build, _, target = maker.SOUNDS["ui_click"]
    again = maker.master(build(random.Random("ui_click 0"), 1.0), target)
    assert max(abs(a - b) for a, b in zip(again, SOUNDS["ui_click.wav"])) < 1e-3
