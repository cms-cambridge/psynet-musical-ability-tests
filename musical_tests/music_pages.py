"""Original instructions, examples and practice for MPT, CA-BAT and PIAT."""

import csv
from functools import lru_cache
from importlib.resources import files

from markupsafe import Markup
from psynet.modular_page import ModularPage, PushButtonControl
from psynet.timeline import CodeBlock, Event, PageMaker, join, while_loop

from .visit_state import visit_variable


@lru_cache(maxsize=3)
def dictionary(instrument):
    path = files("musical_tests").joinpath(f"data/{instrument}-text.csv")
    with path.open(encoding="utf-8", newline="") as stream:
        return {row["key"]: row for row in csv.DictReader(stream)}


# The original audio servers support native media playback without a CORS fetch.
# Scope listeners to this mounted PsyNet page, including on SPA navigation.
PLAYBACK = """
const clip = root.querySelector('[data-music-clip]');
const play = root.querySelector('[data-music-play]');
const status = root.querySelector('[data-music-status]');
let active = true;
function failed(error) {
    if (!active) return;
    play.hidden = false;
    play.disabled = false;
    status.textContent = error.name === 'NotAllowedError' ? '' : config.mediaError;
}
function start() {
    if (!active) return;
    play.hidden = true;
    play.disabled = true;
    status.textContent = '';
    if (clip.error) clip.load();
    clip.play().catch(failed);
}
function ended() {
    trial.registerEvent('clipEnded', {once: true});
}
trial.onEvent('trialStart', start);
play.addEventListener('click', start);
clip.addEventListener('ended', ended);
clip.addEventListener('error', failed);
return () => {
    active = false;
    play.removeEventListener('click', start);
    clip.removeEventListener('ended', ended);
    clip.removeEventListener('error', failed);
    clip.pause();
};
"""


class MusicPages:
    """Construct a fresh PsyNet page for each step of an administration."""

    def __init__(self, instrument, language):
        self.instrument = instrument
        self.language = language
        rows = dictionary(instrument)
        if language == "key" or language not in next(iter(rows.values())):
            raise ValueError(f"Unknown {instrument} language: {language}")
        self.next_key = {"mpt": 15, "cabat": 21, "piat": 24}[instrument]

    def text(self, key, **values):
        if isinstance(key, int):
            if self.instrument == "piat":
                key = f"PIAT_{key:03d}"
            else:
                prefix = "AMPT" if self.instrument == "mpt" else "ABAT"
                key = f"{prefix}_{key:04d}_I_0001_1"
        row = dictionary(self.instrument)[key]
        text = Markup(row[self.language] or row["en"])
        for name, value in values.items():
            text = text.replace("{{" + name + "}}", str(value))
        return text

    def choice(
        self,
        label,
        prompt,
        choices,
        labels,
        *,
        vertical=False,
        bot_answer=None,
        **kwargs,
    ):
        return ModularPage(
            f"{self.instrument}_{label}",
            prompt,
            PushButtonControl(
                choices,
                labels=labels,
                arrange_vertically=vertical,
                bot_response=bot_answer or choices[0],
            ),
            time_estimate=15 if "events" in kwargs else 5,
            **kwargs,
        )

    def info(self, key, **values):
        return self.choice(
            "info", self.text(key, **values), ["continue"], [self.text(self.next_key)]
        )

    def labels(self):
        keys = {
            "mpt": ("AMPT_0005_R_0001_1", "AMPT_0005_R_0002_1"),
            "cabat": (10, 15),
            "piat": (20, 21),
        }[self.instrument]
        return [self.text(key) for key in keys]

    def media(self, label, url, prompt, *, example=False, bot_answer=None):
        if self.instrument == "piat":
            element = Markup(
                '<video data-music-clip src="{}" preload="none" playsinline '
                'style="display:block;max-width:100%;max-height:45vh;width:500px"></video>'
            )
            choices = ["1", "0"] if label == "trial" else ["match", "no_match"]
        else:
            element = Markup('<audio data-music-clip src="{}" preload="none"></audio>')
            choices = ["1", "2"]
        play = (
            self.text("click_here_to_play")
            if self.instrument == "mpt"
            else "Click here to play"
        )
        media = element.format(url) + Markup(
            '<p><button data-music-play hidden disabled type="button" class="btn btn-primary">{}</button>'
            ' <span role="status" data-music-status></span></p>'
        ).format(play)
        return self.choice(
            label,
            prompt + media,
            ["continue"] if example else choices,
            [self.text(self.next_key)] if example else self.labels(),
            bot_answer=bot_answer,
            events={
                "clipEnded": Event(is_triggered_by=None),
                "responseEnable": Event(is_triggered_by="clipEnded"),
                "submitEnable": Event(is_triggered_by="clipEnded"),
            },
            js_page_code=PLAYBACK,
            page_config={
                "mediaError": "Playback failed. Press the play button to try again."
            },
        )

    def scored(self, definition):
        number, length = definition["num"], definition["length"]
        if self.instrument == "piat":
            heading = self.text(17, item_number=number, num_items_in_test=length)
        else:
            key = 12 if self.instrument == "mpt" else 17
            heading = self.text(key, num_question=number, test_length=length)
        question = self.text(19 if self.instrument == "cabat" else 13)
        return self.media(
            "trial", definition["url"], Markup("<p>{}</p>{}").format(heading, question)
        )

    def training(self, media, label, length):
        def example(key, filename):
            return self.media(
                "example", f"{media}/{filename}", self.text(key), example=True
            )

        def practice(key, filename, answer, right, wrong, **values):
            def feedback(participant):
                return self.info(right if participant.answer == answer else wrong)

            return join(
                self.media(
                    "practice",
                    f"{media}/{filename}",
                    self.text(key, **values),
                    bot_answer=answer,
                ),
                PageMaker(feedback, time_estimate=5),
            )

        intro = []
        if self.instrument == "mpt":
            repeatable = join(
                self.info(1),
                example(2, "training/in-tune.mp3"),
                example(3, "training/out-of-tune.mp3"),
                self.info(4),
                practice(13, "training/stim-131-first-mistuned.mp3", "1", 7, 6),
                practice(13, "training/stim-246-second-mistuned.mp3", "2", 7, 6),
            )
            repeat_prompt, repeat_labels, ready = self.text(10), (16, 15), self.info(11)
        elif self.instrument == "cabat":
            repeatable = join(
                self.info(2),
                self.info(3),
                example(4, "practice-items/training1.mp3"),
                example(6, "practice-items/training2.mp3"),
                self.info(8),
                practice(9, "practice-items/training3.mp3", "1", 11, 13, no_example=1),
                practice(9, "practice-items/training4.mp3", "2", 11, 13, no_example=2),
            )
            repeat_prompt, repeat_labels, ready = (
                self.text(14, feedback=""),
                (22, 21),
                self.info(16),
            )
        else:
            intro = join(
                self.info(2),
                self.info(3),
                example(4, "Scale_C_ton.mp4"),
                self.info(5),
                example(6, "Example_Trial_sounded_arr.mp4"),
                self.info(7),
                example(8, "Example_Trial_all_arr.mp4"),
                self.info(9),
                self.media(
                    "example", f"{media}/Example_Trial_complete.mp4", self.text(10)
                ),
                self.info(11),
                self.info(12),
            )
            repeatable = join(
                practice(13, "Prac_Trial_Lvl1.mp4", "match", 14, 25),
                practice(13, "Prac_Trial_Lvl2.mp4", "no_match", 14, 25),
                practice(13, "Prac_Trial_Lvl3.mp4", "match", 14, 25),
            )
            repeat_prompt, repeat_labels, ready = (
                self.text(15),
                (22, 23),
                self.info(16, num_items=length),
            )

        return join(
            intro,
            CodeBlock(
                lambda participant: participant.module_state.var.set(
                    "repeat_training", True
                )
            ),
            while_loop(
                f"{label}_practice",
                condition=lambda participant: visit_variable(
                    participant, label, "repeat_training"
                ),
                logic=join(
                    repeatable,
                    self.choice(
                        "repeat",
                        repeat_prompt,
                        ["repeat", "continue"],
                        [self.text(key) for key in repeat_labels],
                        vertical=self.instrument == "mpt",
                        bot_answer="continue",
                    ),
                    CodeBlock(
                        lambda participant: participant.module_state.var.set(
                            "repeat_training", participant.answer == "repeat"
                        )
                    ),
                ),
                expected_repetitions=1,
            ),
            ready,
        )
