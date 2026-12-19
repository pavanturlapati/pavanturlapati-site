---
title: "I Turned My Weekly Newsletter Into an Automated Video. Here's How."
description: "A practical look at building an automated video companion to Weekly Mashup, using a structured script, a local AI presenter, synchronized captions and a quality-controlled publishing pipeline."
date: 2026-12-23
tags: ["technical", "ai", "quality"]
draft: true
---

Every Tuesday, I publish **Weekly Mashup**, a bulletin covering artificial intelligence, restaurant technology and software testing.

The original idea was simple: keep up with the developments that matter to me, and share them in a format people can read without having to visit a dozen different websites.

The next question was inevitable: **Could I turn the same weekly article into a video without having to record and edit a new presentation every week?**

Not just a collection of pictures with a voice-over. I wanted a consistent presentation, my own voice, relevant slides, captions, and a way to publish the result through the channels I already use.

The result is an automated video companion to Weekly Mashup. This is how I approached it.

[Watch the December 15 briefing on YouTube](https://www.youtube.com/watch?v=rfv3J22lEtE) · [Read the corresponding edition](/weekly/2026-12-15/)

## One source of content, two experiences

I did not want a second AI system researching the same news and potentially arriving at different conclusions.

Instead, the published Tuesday article is the starting point for the Friday video. Readers get the fuller explanation and source links on my website. Viewers get a concise, narrated briefing.

| Tuesday | Friday |
| --- | --- |
| Collect, curate and publish the written edition | Adapt the same edition into a presentation |
| Share a teaser on LinkedIn | Render the video and publish it to YouTube |
| Keep the full source trail on the website | Link the video back to that edition and share it |

Both formats lead to the same source of information. The video is a companion, not a replacement for the article.

## The architecture

Rather than asking a video-generation model to create an entire briefing from a prompt, I broke the workflow into small, independently testable steps.

```text
Published weekly article
        ↓
Structured presentation script
        ↓
Narration and speech alignment
        ↓
Slides + animated presenter + captions
        ↓
Full-HD video and validation
        ↓
YouTube → Website → LinkedIn
```

### 1. Build a structured script

The presentation script organizes the material into scenes, including the spoken words, slide headlines and the sequence in which the points appear.

The goal is not to read every paragraph aloud. It is to preserve the context and attribution while making the story approachable in a different medium.

This separation also means I can revise the presentation without rebuilding the research pipeline.

### 2. Generate narration locally

I use an authorized reference of my own voice with a local speech generation model (Pocket TTS). The system produces narration for individual scenes.

This is not a recording of me speaking live. It is synthesized speech based on my voice, and I disclose that when publishing the videos.

Keeping the voice assets out of the public website repository is an intentional design choice. The regular presenter workflow reads them locally.

### 3. Use one shared timeline

It is easy to generate a voice track and a set of slides. Making them agree is harder.

The audio is aligned to the spoken script, and a shared timeline controls the appearance of slide content, presenter movement and English captions. The presenter animation uses speech timing and visual cues rather than a new generative video model for every scene. When exact speech alignment fails, the timing stage records the fallback and estimates word timings. That makes the limitation visible instead of pretending every caption is perfectly synchronized.

Python, Pillow, OpenCV and PocketSphinx help put these elements together. FFmpeg combines the narration, presenter, slides and subtitle track into a 1920 × 1080 video.

### 4. Validate before publishing

This is the part that interests me most as a quality engineer.

The existence of a video file does not necessarily mean the process worked. The renderer checks its expected 1920 × 1080 resolution, frame count, audio duration and English subtitle track. It extracts the captions from the finished MP4 and compares them with the generated SRT file, then decodes the video to catch rendering errors. The presentation code checks whether slide text fits.

There are also editorial considerations that code cannot completely settle: whether the spoken summary accurately reflects the source, whether a number is missing important context, whether caption timing is accurate, or whether a pronunciation sounds natural. For the December 15 briefing, for example, a news item was excluded from the video because the underlying filing could not be inspected. I would rather leave out a detail than present it with unjustified confidence.

Automation can verify structure and consistency. It does not replace judgment.

### 5. Keep distribution separate from production

The Tuesday article workflow runs on GitHub Actions. The Friday companion is configured to run on my Windows computer, where the voice and presenter assets are available.

Once the video has been rendered and validated, the publishing workflow is designed to upload it to YouTube, embed it in the corresponding weekly article, deploy the website update and then share the video on LinkedIn.

Each destination has its own check. A successful YouTube upload does not prove that the LinkedIn post succeeded. A missing publication receipt must be investigated before retrying, because a retry can otherwise create duplicate content.

The December 15 video is already available on YouTube and embedded in the corresponding website edition. When I drafted this article, its separate Friday LinkedIn publication receipt had not yet been verified. The video production workflow is operational, but I am continuing to validate the complete automated distribution and monitoring handoff.

## Why I chose this approach

AI makes producing the narration and adapting the material easier. But I do not use AI for every decision.

A consistent visual template makes the video recognizable. Deterministic rendering gives me repeatable output. Individual stages make failures easier to diagnose. A recorded publication receipt gives me something more useful than a vague claim that the job ran successfully.

Local rendering avoids a recurring per-video generation service, although compute, electricity and any metered AI usage for the research pipeline still have costs.

The design uses different tools for different responsibilities instead of relying on a single model for an entire finished video.

## The engineering lesson

The biggest lesson for me is that automation is not simply about removing human effort. It is about identifying which steps require judgment and making the remaining steps reliable and repeatable.

The model can help write a script and generate a voice. Traditional software engineering controls timing, validation, rendering, scheduling and publication.

If we treat every component as independently testable, we can improve the presentation without changing the research workflow, and improve the publishing workflow without changing our video renderer.

That is the difference between generating a video and building a video production system.

I plan to continue improving the presenter, captions, source checks and delivery monitoring as the weekly editions grow.

You can explore the [Weekly Mashup archive](/weekly/) and [the original automated bulletin project](/projects/weekly-mashup/) here on my website.
