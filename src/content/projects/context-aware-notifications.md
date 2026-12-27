---
title: "Family Travel Alerts with iPhone Shortcuts and Amazon Echo"
description: "Build a $0 home automation with CarPlay, iPhone Shortcuts and the Voice Monkey API to share travel estimates and arrival updates with family."
date: 2026-12-27
draft: false
---

## Project name

**Family Travel Alerts** connects a car journey to a spoken update on an Amazon Echo.

Travel can be fun. Waiting for someone to arrive can be a different experience. When a journey takes longer than expected, the family may wonder whether to call. The driver may be minutes away, looking for a place to park.

What if the family could hear a useful update without anyone having to reach for a phone?

## Objective

Build a hands-free way to answer two questions about a planned journey. How long might the drive take? Has the vehicle stopped near the expected destination?

Consider a fictional example. A relative is driving to a family gathering. The family agrees on two updates, one when the phone connects to the car near the agreed starting point and another when it disconnects near the destination.

- **At the start** — “Travel update. The estimated drive is about 35 minutes.”
- **At the destination** — “Travel update. The phone disconnected from the car near the destination.”

The second message is deliberately precise. A connection event can suggest arrival. It cannot confirm that someone has arrived safely.

## Tech stack

| Component | Role |
| --- | --- |
| CarPlay | Signals when the iPhone connects or disconnects |
| iPhone Shortcuts | Checks the event against the planned journey and prepares the message |
| Maps through Shortcuts | Estimates driving time to the selected destination |
| Voice Monkey Announcement API | Accepts an authenticated request containing the spoken message |
| Alexa routine and Amazon Echo | Route the announcement to the selected speaker and play it aloud |

**How does this stay at $0?** Assuming the devices, CarPlay support and internet access are already available, there is no additional hardware to buy or server to host. [Voice Monkey’s free plan](https://voicemonkey.io/pricing) includes 200 requests per month. Two announcements to one speaker for 30 journeys would use 60 requests. Allow room for tests, retries and other automations sharing the account.

## Approach

**CarPlay event → Shortcuts location check → message → Voice Monkey → Alexa routine → Echo**

The key design choice is where to make the decision. Shortcuts evaluates the journey on the phone before contacting Voice Monkey. The announcement request only needs a token, a speaker identifier and the words to say. It does not need the route or coordinates.

### 1. Get a test message playing on the Echo

Start at the speaker end. If a fixed test message plays, the Alexa setup is less likely to be the problem when debugging the first version of the shortcut.

1. Enable the Voice Monkey skill in Alexa and link the account. In the Voice Monkey console, create a **Speaker** with a neutral label such as “Travel Alerts.”
2. In the Alexa app, open **More → Routines → +**.
3. For the event, choose **Smart Home → Alexa Voice Monkey v3 → VM Speakers**, then select “Travel Alerts.”
4. Under **Add action → Skills**, choose **Voice Monkey**. Under **From**, select the physical Echo that should speak. Save the routine.
5. Use the [Voice Monkey Playground](https://voicemonkey.io/docs/api/playground) to send “Travel alert test” to the Speaker. Check that the intended Echo plays it.

A Voice Monkey **Speaker** handles dynamic speech. A **Routine Trigger** is for starting a predefined Alexa routine. The distinction matters because the estimated drive time changes from one journey to the next. See the [device setup guide](https://voicemonkey.io/docs/getting-started/add-device) for the Alexa configuration.

### 2. Build one reusable announcement shortcut

In Shortcuts, create a shortcut called **Speak Travel Update**. Both automations will pass it a text message as **Shortcut Input**. This keeps the API configuration in one place.

Add **Get Contents of URL**, expand its options and configure the [Announcement API](https://voicemonkey.io/docs/api/announcement).

- **URL** — `https://api-v3.voicemonkey.io/announce`
- **Method** — `POST`
- **Request Body** — `JSON`

Add three text fields. The following example shows what a request looks like with sample speech.

```json
{
  "token": "YOUR_VOICE_MONKEY_TOKEN",
  "device": "YOUR_SPEAKER_ID",
  "speech": "Travel update. The estimated drive is about 35 minutes."
}
```

Use the Speaker ID from Voice Monkey for `device`. For `speech`, insert the **Shortcut Input** variable instead of typing the sample sentence. Test it with a separate **Text** action followed by **Run Shortcut → Speak Travel Update**, passing the text as input.

Inspect the response with **Get Dictionary Value** for the key `success`. A successful response means the service accepted the request. To test the full chain, have a listener confirm what actually played.

### 3. Configure the two CarPlay events

In **Shortcuts → Automation**, create two personal automations using the [CarPlay travel trigger](https://support.apple.com/guide/shortcuts/apd8ebfc4e8e/ios). Choose **Connects** for one and **Disconnects** for the other. Select **Run Immediately** for each. Complete the first permission prompts while parked.

For this example, configure a start point and a destination privately in Shortcuts. Use a small radius around each point to allow for parking and location uncertainty. Start with a test radius such as 200 metres and adjust it to the surroundings. A nearby road inside that radius can also match.

**When CarPlay connects**

1. Use **Get Current Location**, then **Get Distance** to measure the direct distance to the start point. Use the same units as the radius.
2. Add an **If** action that checks whether the distance is less than the start radius.
3. Inside the block, use **Get Travel Time** with driving selected, from the current location to the destination.
4. Insert the travel time variable into a **Text** action. Pass the text to **Run Shortcut → Speak Travel Update** before **End If**.

**When CarPlay disconnects**

Repeat the location check against the **destination**. Inside that condition, pass the near-destination message to the same announcement shortcut. A stop along the way, outside the destination radius, should produce no announcement.

### 4. Test the silence as carefully as the speech

Consider two shortcuts with exactly the same location check. One calls the announcement shortcut inside **If**. The other calls it immediately after **End If**. Both can pass a test at the expected location. Only a test outside the radius exposes the misplaced call.

| Test while parked | Expected result |
| --- | --- |
| Connect near the selected start point | One estimated drive time |
| Connect elsewhere | No announcement request |
| Disconnect at an intermediate stop outside the destination radius | No announcement request |
| Disconnect near the destination | One near-destination update |
| Location or travel time unavailable | No invented estimate or arrival claim |
| Disconnect and reconnect several times inside a matching area | Check for repeated alerts |

To test both branches without driving, use a temporary test location and vary the radius so the same position falls first inside, then outside it. Restore the intended settings afterward. Check the service logs as well as the speaker. A muted Echo and a correctly skipped request can sound identical.

### 5. Handle repeated connections and unplanned trips

The basic version assumes a planned journey. Connecting at the chosen start point does not tell the phone where the driver intends to go.

For occasional trips, enable the automations only for the agreed journey. A more advanced version could store a local trip status with an expiry time. Set it to **Ready** before the trip, change it to **In progress** after the start update is accepted, and mark it **Complete** after the destination update is accepted. Ignore events that do not match the current status. This also reduces duplicate announcements after a brief reconnection.

## Benefits

The family gets a useful estimate without calling the driver. The same announcement shortcut serves both events, and the family can choose how much detail is spoken in a shared room. No continuous location feed is needed.

## Limitations

- **Timing.** A phone can connect before the car moves or disconnect while the journey continues. The estimate reflects conditions at the time of the request.
- **Delivery.** The phone, network, API, Alexa routine and speaker all need to work. A missed update is inconclusive. This system cannot detect emergencies or guarantee anyone’s safety.
- **Privacy.** Agree on the updates with the traveler and listeners. Voice Monkey receives the speech text, and routing may involve a mapping service. Keep names, addresses and coordinates out of announcements. Remove tokens, device IDs and saved locations before sharing a shortcut or screenshot.

## Conclusion

The most useful part of this integration is deciding when a family needs an update. Two well-timed messages can answer common travel questions while leaving the details of the journey private.

Would a different event be more useful to your family? If you’ve built something similar or have an idea for improving it, please reach out. Let’s compare notes.
