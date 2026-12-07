# Chat

A chat conversation built in EffectCraft: you type a message into the input, hit send, and it lands in the
chat. Then the reply comes back. The whole thing is one comp, made by one script from a list of lines, so a
longer conversation means adding lines to the list.

![Chat: typing, sending and the reply](chat.gif)

## How it works

1. **You type.** Your line types out letter by letter in the input box, with a caret that follows the letters.
   The send button goes dark as soon as there's text in the box.
2. **You send.** The send button presses in, the input clears and the button goes back to grey.
3. **Your message lands.** It slides in from the right, moving left, onto its own row in the chat.
4. **The reply comes back.** It appears at once, sliding in from the left, moving right. Replies don't type.
5. **The chat scrolls.** Before each new message, everything above moves up to make room, so nothing ever passes
   through the input box.

Every bubble is sized from the real width of its text, so a long line gets a long bubble with the same padding
all round.

Look: a light page, a grey input box, grey bubbles for both sides, Inter at 40 px, a round send button with an
up arrow. 1920×1080 at 30 fps.

## Making your own conversation

The lines are at the top of [`buildChat.jsx`](buildChat.jsx):

```js
var DIALOGUE = [
  { who: "me", text: "my names sam whats your name?" },
  { who: "ai", text: "My name is ChatGPT." },
  { who: "me", text: "Can I trust you?" },
  { who: "ai", text: "Maybe." }
];
```

`me` is the person typing (right side) and `ai` is the reply (left side). Add, remove or change lines, then run
the script on the project open in EffectCraft:

```sh
effectcraft-cli script --bridge 9877 projects/chat/buildChat.jsx
```

The app has to be started with `--control 9877` for `--bridge` to reach it. The script deletes any comp called
`Chat` and builds it again, working out the timing from the length of each line. Everything else in the project
stays as it was.

## Changing the look or the timing

The settings sit just under the lines in `buildChat.jsx`:

| Setting | What it changes |
|---|---|
| `TYPE_ME` | Seconds per letter while you type (0.05) |
| `PAUSE_SEND` | Wait between finishing typing and pressing send |
| `PAUSE_REPLY` | Wait between your message landing and the reply |
| `PAUSE_NEXT` | Wait before the next line starts |
| `SIZE`, `FONT` | Text size and font |
| `PAGE`, `INPUT`, `ME_BUBBLE`, `AI_BUBBLE` | Colours, as 0–1 RGB |
| `SEND_IDLE`, `SEND_ACTIVE` | Send button colour when empty and while typing |
| `BOX_Y`, `BOX_W`, `THREAD_BOTTOM` | Where the input box and the chat sit |

## Rendering

The comp uses no plug-ins, so a headless render matches what the app shows:

```sh
effectcraft-cli render --project projects/showreel/showreel.ecproj --comp Chat --out chat.mp4 --audio off
```

`chat.gif` above came from that render: `ffmpeg -i chat.mp4 -vf "fps=15,scale=960:-1" chat.gif` (with a palette
pass). The mp4 stays local, like every other render.

## Where it came from

The lines and the light, grey look are taken from the typing scene in the Log launch film
(`textAnimations/launchFilm_final.ecproj`, comps `screen ui chat` and `screen ui trust`). That scene is on a CRT,
in two separate comps, and only its own lines fit. This version drops the CRT, is a single comp, and takes any
conversation.
