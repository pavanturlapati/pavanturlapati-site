---
title: "It Is YOU, Yet It Is Not YOU: My First Step Toward a Digital Twin"
description: "My first practical step toward a digital twin: an automated video presenter using my voice and likeness, with local AI and open-source software."
date: 2026-12-23
linkedin: "https://www.linkedin.com/feed/update/urn:li:share:7541490448972914688/"
tags: ["technical", "ai", "quality"]
draft: false
---

Imagine an AI agent that thinks like you, acts like you, speaks in your voice and even looks like you.

**It is YOU, yet it is not YOU.**

I wanted to build a solution around this concept. With AI at our fingertips, I began exploring different approaches with one key objective: keep the additional cost as close to $0 as possible.

After experimenting with different technologies, I am happy to share that my first implementation is working. And I have a published video demonstration to prove it.

The broader ambition is a digital extension of myself. My first step is a digital presenter that uses my voice and likeness to deliver content that I curate. It is not an autonomous replica of my thinking or personality, but it brings the idea a little closer to reality.

Curious about how I built it? Read on.

**[Watch the working video example on YouTube](https://www.youtube.com/watch?v=rfv3J22lEtE)**

## 1. Problem statement

Writing and publishing an article is already a significant investment of time. Turning that article into a video requires another round of work: adapting the script, recording narration, preparing visuals, editing, synchronizing captions and publishing.

I publish **Weekly Mashup**, a Tuesday briefing about artificial intelligence, restaurant technology and software testing. I wanted to make that same information accessible to people who prefer watching a video, without having to record a new presentation every week.

Could a system present my content using an AI-generated version of my own voice and an animated version of my likeness, while keeping the content, quality and publishing process under my control?

I wanted:

- A single source of editorial content, rather than a second round of independent AI research.
- A consistent digital presenter, recognizable across weekly videos.
- Narration, slides and captions that follow the same timeline.
- Repeatable production without manual video editing for every episode.
- A low-cost architecture using my existing computer and infrastructure.

## 2. Approach

I decided to separate the tasks that benefit from AI from those that traditional software engineering can perform reliably.

AI assists with adapting the source content into a presentation script and generating speech. Conventional code handles rendering, timing, validation and distribution. I remain responsible for editorial decisions, reviewing sources and the presentation script, and overseeing the release.

Instead of asking a single AI model to generate a finished video, I treat the video as a composition of independently testable components. This allows me to replace one component without rebuilding the entire solution.

The Tuesday article remains the source of truth. The Friday video is a companion to it, not a separate news report. The written edition retains the fuller context and source links; the video presents a concise briefing.

## 3. Solution and architecture

The solution combines a structured script, local speech synthesis, an animated visual presenter and deterministic video rendering.

```text
TUESDAY: Published Weekly Mashup article
                    |
                    v
          Structured presentation script
                    |
      +-------------+----------------+
      |                              |
      v                              v
  Voice synthesis               Scene / slide plan
   (Pocket TTS)                      |
      |                              |
      v                              |
  Audio track + script               |
      |                              |
      v                              |
  Speech alignment                   |
  (PocketSphinx)                     |
      |                              |
      v                              v
  Shared timeline + scene / slide plan
          |              |              |
          v              v              v
     Timed slides   Animated presenter   English captions
       (Pillow)         (OpenCV)              (SRT)
          |              |              |
          +--------------+--------------+
                         |
      Narration audio -->+
                         v
                Video composition (FFmpeg)
                         |
                         v
                  Quality validation
                         |
                         v
      FRIDAY: Planned distribution (verify each stage)
               YouTube -> Website -> LinkedIn
```

### Content preparation

The system adapts the published article into a structured presentation script. Each scene has spoken text, slide headlines and a defined sequence. This keeps the video anchored to the original content and makes editorial changes easier.

### Voice and visual identity

Pocket TTS generates narration locally using an authorized reference of my own voice. The visual presenter uses my likeness and is animated using OpenCV and speech timing cues. It is not a live recording of me.

My voice reference and presenter assets are kept out of the public website repository. The regular video production workflow uses them locally. I disclose the synthetic narration when publishing the videos.

### Synchronization and rendering

The narration needs to match what viewers see. PocketSphinx helps align the spoken audio with the script, creating a shared timeline for the presenter, slide content and English captions. If exact alignment fails, the system records the fallback and estimates word timing rather than assuming that synchronization succeeded.

Pillow creates slides, OpenCV animates the presenter, and FFmpeg composes these elements with the narration and subtitle track into a Full HD (1920 × 1080, 30 fps) MP4.

### Quality validation

As a quality engineer, this is where the project gets particularly interesting for me.

A generated file is not necessarily a good video. Before publishing, the pipeline checks:

- Resolution, expected frame count and audio duration.
- Whether slide text fits the layout.
- The existence of the English caption track, comparing captions extracted from the final MP4 with the generated SubRip (SRT) subtitle file.
- Whether the finished video can be decoded successfully.

These checks verify structural integrity, not editorial accuracy or natural speech. Source verification, pronunciation and caption synchronization still benefit from human review. For the December 15 briefing, for example, a news item was left out of the video because its underlying filing could not be inspected.

### Publishing

The Tuesday research and article workflow runs in GitHub Actions. The Friday presenter workflow is configured to run on my Windows computer using its local assets. After validation, the publishing sequence is designed to upload to YouTube, embed the video in the corresponding website edition and share it on LinkedIn.

A successful upload does not establish that every destination succeeded. Each publishing step needs its own confirmation to help prevent duplicate posts.

The December 15 video is already available on YouTube and embedded in the [corresponding Weekly Mashup edition](/weekly/2026-12-15/). The separate Friday LinkedIn publication receipt was not verified at the time of writing, so the complete distribution handoff remains a point of ongoing validation.

## 4. Alternatives and trade-offs

Here are the alternatives relevant to this design decision. This is a comparison of approaches, not a claim that I benchmarked each option.

| Approach | Advantages | Trade-offs |
| --- | --- | --- |
| Record and edit manually | Natural expression; complete creative control | Repeated time and effort for every episode |
| Hosted AI avatar/video service | Convenient integrated generation | Usage limits, potential recurring cost, less control over voice and likeness assets |
| Fully generative video model | Creative, dynamic visuals | Consistency and precise timing can be harder to control; compute requirements may be substantial |
| Local AI + deterministic rendering | Repeatable output, control of assets, modular implementation | Requires initial engineering, local compute and ongoing maintenance |

I chose the fourth approach because it fits the requirements of a recurring technical briefing. If the goal were cinematic storytelling, I might make different decisions.

## 5. Advantages and limitations

The advantages are a reusable production pipeline, a consistent identity, control over personal voice and likeness assets, and lower dependence on commercial video-generation services. The same architecture can potentially support educational content, product demonstrations or other recurring updates.

My objective is near-zero **additional software and video-generation subscription cost**, not zero economic cost. I use my existing computer and infrastructure; electricity, hardware, and any metered AI research usage remain relevant.

The current presenter is not a complete digital twin. It does not independently replicate my judgment, personality or real-time expressions. The speech and visual movement can be improved, and the publishing handoff needs continued monitoring. I also believe that synthetic voice and likeness should only be used with authorization and clearly disclosed to audiences.

## 6. Technology stack

| Technology | Responsibility |
| --- | --- |
| Python | Scene orchestration, rendering and validation |
| Pocket TTS | Local speech synthesis using my voice reference |
| PocketSphinx | Speech alignment and timing assistance |
| Pillow | Slide generation and text layout |
| OpenCV | Visual presenter animation and frame processing |
| FFmpeg / ffprobe | Video composition, media inspection and decode checks |
| GitHub Actions | Weekly article automation and website deployment |
| Windows Task Scheduler | Local presenter production schedule |
| YouTube and LinkedIn APIs | Video upload and social distribution |

## 7. Summary and working example

The first working implementation proves that a recurring written briefing can be transformed into a narrated presentation featuring my synthetic voice and an animated version of my likeness.

The larger idea is not limited to video. It is about exploring how AI can extend our ability to communicate, while keeping the human in control of what is said and shared.

Next, I want to improve the naturalness of the presenter, check caption timing, and validate the complete Friday publishing handoff.

- [Watch the video demonstration](https://www.youtube.com/watch?v=rfv3J22lEtE)
- [Read the source article](/weekly/2026-12-15/)
- [Explore the Weekly Mashup project](/projects/weekly-mashup/)

## 8. Let's exchange ideas

What started as an ambitious idea has become a working first step. I am excited to see what else we can build on top of it.

What other use cases do you see for this concept? Would you design the architecture differently? Are there technologies or approaches worth exploring that could bring us closer to this vision?

If you have feedback, questions, suggestions or simply want to exchange ideas, please reach out or connect with me. I would love to hear from you.

Let's learn and build together.

— Pavan T
