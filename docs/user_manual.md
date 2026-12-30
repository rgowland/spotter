# Spotter User Manual

Spotter turns a video of a bouldering attempt into movement tips and a training plan aimed at what held you back.

> **Prototype — please read.** This is an early prototype. It runs on a single computer and doesn't yet protect your data the way the finished app will (no encryption, no secure connection). Only use it on a trusted machine, and only with videos of climbers who have agreed to take part.

Want to help improve Spotter with your own wall photos or attempt videos? See [the photos and videos we need](contributing_photos_and_videos.md).

This manual grows with the app: each development stage adds the features it delivered and a set of **Try it** scenarios you can follow to see them working. See the [implementation plan](../sys_eng/implementation_plan.md) for the stages.

## What you can do now

*Stage 3 (wall sections and video intake).* You can create an account, describe your climbing and body, and delete your account with all its data. You can photograph a wall or boulder, pick a problem by hold colour (or, on a home wall, from every hold Spotter finds), fix the holds, tag holds by hand outdoors, mark start and top holds, and set the wall's scale and angle. You can mark the flat sections of a wall so Spotter straightens them and ignores everything around them. You can upload videos of your attempts: Spotter converts them so they play in any browser, checks whether they're good enough to analyse, and shows the problem's holds on the video. Movement analysis arrives in stage 4.

## Getting started

Spotter runs on your own computer and you use it in a web browser. Someone on the development team will normally set it up for you; the full installation steps are in the [README](../README.md#installation).

1. In the Spotter folder, start the server:

   ```bash
   uv run python -m app
   ```

   You'll see a line like `Uvicorn running on http://127.0.0.1:8006`. The number at the end is the port, set in the `.env` file.
2. Open that address (e.g. `http://127.0.0.1:8006`) in your browser.
3. To stop Spotter, press **Ctrl+C** in the window where you started it.

Spotter only accepts connections from the same computer, on purpose: the prototype isn't secure enough to be reachable from other machines.

## Features

### Home page

The home page is where you'll start a new analysis and see your current training plan. For now it shows what's available so far, and links to sign up or log in. The orange banner at the top is a reminder that this is a prototype.

### Health check

`/health` (e.g. `http://127.0.0.1:8006/health`) shows whether Spotter and its database are working. It's mainly for troubleshooting: if something seems wrong, open it and check both say `ok`.

### Creating an account and logging in

Choose **Sign up** at the top of any page and enter your email address and a password of at least 8 characters. You're logged in straight away and taken to **My account** to set up your profile.

Next time, choose **Log in**. A login lasts 14 days unless you choose **Log out**. Forgotten your password? Spotter can't email you yet, so ask the person who runs your Spotter prototype to reset it; that also logs you out everywhere.

Each person sees only their own account and data.

### Your climbing profile

On **My account**:

- **Your climbing:** where you mostly climb (gym, home wall or outdoor) and the training equipment you have. Later, training plans only include exercises your equipment allows.
- **Injury history:** add each injury with the body area, the side, and whether it's current, recovering or past, plus an optional note. Plans will avoid loading injured areas. Remove an entry with its **Remove** button.

### Body measurements

Height is required; weight and arm span are optional. They let Spotter scale its analysis to your body (for example, how far a reach is compared with your arm span).

Choose **Metric (cm, kg)** or **Imperial (ft/in, lb)** and select **Use these units**; the form and your saved values switch to those units. Spotter stores everything in metric, so switching never changes your measurements.

### Deleting your account

At the bottom of **My account**, type your email address and choose **Delete my account**. This permanently deletes your account, profile, measurements, walls, problems and every photo and video you've uploaded. It can't be undone.

### Walls

Choose **Walls** at the top of any page. A *wall* is one photo of a section of wall or a boulder. Problems on it share its photo, holds, scale and angle.

To add one, give it a name, choose **Gym**, **Home** or **Outdoor**, pick a photo (JPEG, PNG or WebP) and select **Upload**. Spotter turns the photo the right way up and stores a fresh copy with **no location, time or camera details**. The original file is never kept, so a photo taken at a crag doesn't reveal where you were.

**Tips for a good wall photo:**

- Stand far enough back to fit the whole problem.
- Face the wall squarely, with the phone level. Avoid wide-angle (0.5×) mode, which bends the edges of the photo.
- Use even light, without strong shadows or bright patches on the holds.
- Include something of known length, such as a tape measure, so you can set the scale.

To remove a wall, its holds, problems and photo, use **Delete wall** at the bottom of its page.

### Wall sections

A photo is rarely taken straight on, and walls often have brick, sky or people around them. Marking the wall's **sections** fixes both.

1. On the wall's page, choose **Mark a wall section** above the photo.
2. Tap the four corners of one flat part of the wall, in any order. A purple shape shows the corners as you tap.
3. Optionally enter the section's real width and height (cm or inches, matching your units). Then distances on that section are measured in metres.
4. Select **Add section**. The section is outlined and numbered on the photo.

Repeat for each flat part (up to 6), for example the two sides of a wall split by a pillar, or a kicker below an overhang. Each section is straightened separately, so a wide-angle photo with slightly curved edges still works.

- **View straightened** shows the section as if you'd photographed it straight on.
- Once a wall has sections, Spotter only looks for holds **inside** them.
- To change a section, delete it and mark it again.

### Problems and the hold editor

On a wall's page, give a new problem a name and choose a **Hold colour**:

- **Gym walls:** choose the problem's colour.
- **Home walls:** keep **Any colour: find every hold**. Home-wall problems use holds of any colour, so Spotter finds every hold and you pick the problem's holds from them.
- **Outdoor rock:** the choice is **No colour: tag holds by hand**.

Select **Create problem** to open the hold editor.

- **Detect holds** (colour problems) finds the holds of that colour; **Find all holds** (any colour) finds every hold on the wall, whatever its colour. Found holds are outlined in orange. Detection isn't perfect, so check the result and fix it. Marking wall sections first gives much better results on home walls. If the depth model has been downloaded (see the README), detection also looks for holds that stand out from the wall, which finds holds whose colour is close to the wall's, such as white holds on a white wall.
- With **Add or remove holds** selected:
  - tap an outlined hold to take it out of the problem;
  - tap an empty spot to tag a new hold there;
  - tap a dashed outline to add it. Dashed outlines are holds on the wall that aren't in this problem, for example holds another problem uses.
- With **Mark start holds** or **Mark top holds** selected, tap a hold to mark it (**S**, green; **T**, yellow). Tap it again to unmark it.
- The line under the photo counts the holds. It says **Ready for analysis** once there is at least one start hold and one top hold.
- After detection, Spotter shows how many holds it found and how many corrections you made. This helps the team improve detection.

### Scale and wall angle

Spotter needs to know how big things on the photo are, and how steep the wall is.

- **Scale:** on the wall's page, tap both ends of something of known length on the photo. A blue line appears. Enter its real length (cm or inches, matching your units) and select **Set scale**. The page then shows, for example, *1 m ≈ 400 px*. To correct it, draw the line again.
- **Wall angle:** enter degrees from vertical and select **Set angle**. 0 is vertical, positive numbers are overhangs (e.g. 30) and negative numbers are slabs (e.g. −10).

### Attempt videos

At the bottom of a problem's page, under **Attempts**, choose a video of yourself on the problem and select **Upload video**. Read **[How to film an attempt](#filming-an-attempt)** first.

Spotter then:

- converts the video so it plays in any browser (an iPhone `.mov` is fine);
- removes the sound, location and phone details, and keeps only the converted copy;
- checks the video's quality;
- finds the wall in the video and draws the problem's holds on it.

This takes a few seconds to a minute; the page updates by itself. Videos can be up to 3 minutes long.

**Video quality.** The attempt page says **Good enough to analyse** or **Too poor to analyse**, with the reasons:

| Message | What to do |
|---|---|
| Too dark / too bright | Film in better, even light; don't film into the sun or a window |
| The camera moved | Use a tripod or prop the phone against something steady |
| Couldn't find a climber | Make sure you're in the video, moving, for the whole climb |
| Goes out of frame *(warning only)* | Stand further back so the whole problem stays in view |
| Very short, or low resolution *(warnings only)* | Film the whole attempt; use your phone's normal video setting |

A video that's too poor to analyse is kept, and you can still watch it, but Spotter won't analyse it.

**Holds on the video.** Circles on the video show where the problem's holds are (green for start, yellow for top). Spotter finds them by matching the wall photo to the video. If it can't, and the wall has sections, it shows a picture of the wall from the video: tap the four corners of the section it names (the same corners you marked on the wall photo) and select **Save corners**. Without sections, mark them on the wall page first.

**Deleting.** **Delete attempt** removes the video and everything worked out from it. Deleting a problem or a wall also deletes its videos.

### Filming an attempt

The same advice is on the **How to film an attempt** page in the app.

- **Keep the camera still:** a tripod, or the phone propped on a bag.
- **Get the whole problem in view:** start holds, top hold and your whole body, from start to finish.
- **Face the wall,** roughly level with the middle of the problem.
- **Use good light:** don't film into the sun or bright windows.
- **Film the whole attempt,** from before you pull on until after you top out or come off.
- **Only you in the shot:** other people moving confuse the analysis, and they haven't agreed to be filmed.

## Try it

Scenarios to check the features built so far. Each stage adds its own.

### Stage 0 — Foundations

1. **Start Spotter and open the home page.** Start the server (see [Getting started](#getting-started)) and open the address in your browser. You should see the heading **Ready to climb?** and the prototype banner.
2. **Check the app is healthy.** Open `/health`. You should see `{"status":"ok","database":"ok"}`.

### Stage 1 — Accounts and body profile

1. **Sign up, log out and log back in.** Sign up with an email and password. You land on **My account** with a welcome message. Choose **Log out**, then **Log in** with the same details; the home page says you're logged in.
2. **Fill in your profile.** On **My account**, choose where you climb, tick some equipment and select **Save climbing details**. Add an injury (e.g. shoulder, left, recovering). Enter your height and select **Save measurements**. Change your height and save again: the new value is shown.
3. **Try imperial units.** Choose **Imperial (ft/in, lb)** and **Use these units**. Your height now shows in feet and inches. Enter a weight in pounds and save; it's shown in pounds.
4. **Check accounts are private.** In a private browser window, sign up as a second person. Their **My account** page shows none of the first person's details.
5. **Delete the second account.** As the second person, type their email at the bottom of **My account** and choose **Delete my account**. You're told the account was deleted, and logging in with those details no longer works.

### Stage 2 — Walls and problems

1. **Detect holds on a gym wall.** Choose **Walls**, upload a photo of a gym wall with **Gym** selected, and create a problem with a hold colour (e.g. red). Select **Detect holds**: the holds of that colour are outlined in orange.
2. **Fix the holds and mark start and top.** With **Add or remove holds** selected, tap a wrongly detected hold to remove it, and tap a missed hold to add it. Choose **Mark start holds** and tap the start hold(s), then **Mark top holds** and tap the top hold. The editor says **Ready for analysis**.
3. **Set the scale and angle.** On the wall's page, tap both ends of something of known length (e.g. a 1 m tape) and enter its length. The page shows *1 m ≈ … px*. Enter the wall angle (e.g. 20): the page shows *20° overhang*.
4. **Tag an outdoor boulder by hand.** Upload a boulder photo with **Outdoor** selected and create a problem with **No colour: tag holds by hand**. There's no **Detect holds** button. Tap each hold to tag it, then mark start and top.
5. **Check location data is removed.** Take a photo with location services on, and check that the file contains GPS data (e.g. in your computer's file properties, or `exiftool photo.jpg`). Upload it as a wall, open the wall's photo in a new tab and save it. The saved copy has no location, time or camera details.

### Stage 3 — Wall sections and video intake

1. **Straighten a wall photographed at an angle.** Upload a photo of a home wall taken from one side. Choose **Mark a wall section**, tap the four corners of a flat part of the wall and select **Add section**. Select **View straightened**: the section appears as if photographed straight on.
2. **Find every hold on a home wall.** On that wall, create a problem with **Any colour: find every hold** and select **Find all holds**. Holds of every colour inside the section are outlined, and nothing on the brick, sky or ground around it is.
3. **Upload an iPhone video.** On the problem, upload an iPhone `.mov` of an attempt. After processing, the video plays in the browser, and the page says whether it's good enough to analyse.
4. **See a quality warning.** Upload a dark or badly framed video. The page says **Too poor to analyse** (or shows a warning) with the reason, e.g. *too dark*.
5. **See the holds on the video.** Open a processed attempt: circles mark the problem's holds in the right places on the wall in the video.
6. **Delete a video.** Select **Delete attempt** and confirm. The attempt is gone from the problem's list.

## Known limitations

- Prototype only: run on a trusted machine, with consenting test climbers.
- No movement analysis yet: videos are converted, checked and matched to the wall, but not analysed (stage 4).
- Each wall is one photo; a wall too big for one photo has to be split into several walls.
- Colour detection is confused by similar colours, strong shadows and chalky or multicoloured holds; finding every hold can miss plain dark holds on dark walls and pick up pale patches or knots. Check and fix the result.
- Wall sections are four-cornered; without a real size, a section's proportions are estimated.
- The camera must stay still: hand-held videos are flagged as too poor to analyse.
- The climber check looks for movement, so other people moving in the video can fool it.
- If Spotter is restarted while a video is processing, upload that video again.
- Scale and angle are entered by you; automatic estimates come later.
- Zooming the photo relies on your browser's own zoom.
- No password reset by email; the person running the prototype resets passwords.
- Videos are uploaded through the browser; there is no phone app yet.
