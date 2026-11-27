# Developing PsyNet musical ability tests

This repository contains a Python library and runnable PsyNet experiments under
`examples/`. When implementing or reviewing a port, start with PsyNet's
[implement-experiment skill][implement] and follow its **Read first** links
before choosing how to build the experiment. Use the original R instrument
as the specification for the participant experience and scoring.

## Find the guidance for the task

| When working on | Read in the [PsyNet experiment skills directory][skills] |
| --- | --- |
| Selecting the next item, updating scores, or storing trials | `make-experiment-adaptive/SKILL.md` and `develop-experiment-back-end/SKILL.md`. Read the linked timeline guidance on when a page maker runs again. |
| Stimulus hosting or deployment | `develop-experiment-back-end/SKILL.md` and its `code/using_stimuli` reference. Check the bank size and how the participant's browser will fetch the audio. |
| Playback, response timing, or participant-facing controls | `develop-experiment-front-end/SKILL.md` and `playwright-testing/SKILL.md`. Compare the interaction with the original instrument in a browser. |
| Recording a participant walkthrough | `record-participant-video/SKILL.md`, including its audio capture and verification guidance. |

The links below open at the revision in [the example's requirements](examples/mdt/requirements.txt),
so they work before installation. When changing the PsyNet pin, update these
links in the same change.

After installing the pinned experiment environment, you can also read the
skills locally. From the repository root:

```sh
cd examples/mdt
psynet scripts scaffold --skip-constraints
```

Open `.cursor/skills/psynet/implement-experiment/SKILL.md` from that directory.
These are Markdown files any editor or agent can read. The scaffold creates
missing experiment boilerplate as well. Use `psynet docs show code/writing_a_timeline`
to open a referenced manual page when the installation includes the manual.
For installations without it, open the same page under the [pinned manual
source][manual], e.g. `code/writing_a_timeline.rst`. In a PR or handover,
identify the guidance that informed the implementation and the check that
exercised the behaviour.

[implement]: https://gitlab.com/PsyNetDev/PsyNet/-/blob/7a53b1292ca709f9ad9647645e9cfbdf322e6adc/.cursor/skills/experiment/implement-experiment/SKILL.md
[skills]: https://gitlab.com/PsyNetDev/PsyNet/-/tree/7a53b1292ca709f9ad9647645e9cfbdf322e6adc/.cursor/skills/experiment
[manual]: https://gitlab.com/PsyNetDev/PsyNet/-/tree/7a53b1292ca709f9ad9647645e9cfbdf322e6adc/docs
