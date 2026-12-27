---
title: "Daddy Is on the Way"
description: "How I use CarPlay and iPhone Shortcuts to tell my family through our Echo when I reach the office and how long the drive home might take."
date: 2026-12-27
draft: false
---

## Project name

**Daddy Is on the Way** is a home alert I built with an iPhone, CarPlay and an Amazon Echo.

## Objective

I wanted my family to know when I’d reached the office and when I was heading home, without having to call or text. On the way home, I wanted to answer the obvious follow-up question, too. “How long will you be?”

I wanted both updates to happen automatically, with no new hardware, no server to run and no app to build.

## Tech stack

- **CarPlay** tells my iPhone when I connect or disconnect.
- **iPhone Shortcuts** checks my location and estimates the drive home.
- **[Voice Monkey](https://voicemonkey.io/docs/api/announcement)** sends the message to our Echo.
- **Amazon Echo** reads it aloud at home.

## Approach

1. Enable the Voice Monkey skill, create a Speaker and link it to the Echo in the Alexa app.
2. In Shortcuts, create two personal automations for CarPlay. Set one to run when CarPlay disconnects and the other when it connects. Choose **Run Immediately** for both.
3. In each automation, get the current location and measure the distance to the office. Add an **If** block that checks whether that distance is within your chosen limit.
4. On disconnect, send “Daddy has reached the office” from inside the block.
5. On connect, use **Get Travel Time** inside the block to estimate the drive home. Include that result in the announcement.

For each message, use **Get Contents of URL** to send a POST request to `https://api-v3.voicemonkey.io/announce`. Choose JSON for the request body. Here’s the homebound example.

```json
{
  "token": "YOUR_TOKEN",
  "device": "YOUR_DEVICE_ID",
  "speech": "Daddy is on the way. He will be home in about [Travel Time]."
}
```

Insert the travel time result as a Shortcuts variable in place of `[Travel Time]`. For the arrival message, change the speech and skip the travel time calculation.

### My favourite QA moment

Where I put the announcement mattered. If I put the POST request after **End If**, the phone checked my location and then sent the announcement either way. Moving the request inside the **If** block made the location check work as intended.

To test away from the office, temporarily increase the distance limit enough to include your current location. Then restore the original limit and test again from the same spot. This time, the Echo should stay quiet.

## Benefits

- My family gets both updates without a call or text.
- The homebound message includes an estimated travel time.
- I used the phone, car and Echo I already had.

## Limitations

CarPlay knows when I connect. It can’t tell where I’m going. If I leave the office for lunch, the Echo could still announce that I’m heading home. The travel time is also a snapshot and won’t update if traffic changes.

The announcement text passes through Voice Monkey, so I keep addresses out of it. Treat the token like a password and remove it from screenshots and shared shortcuts.

## Conclusion

The most useful test was the one where the Echo stayed quiet. Next, I’m considering letting my family ask the Echo for my latest status.
