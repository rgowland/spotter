# Spotter User Manual

Spotter turns a video of a bouldering attempt into movement tips and a training plan aimed at what held you back.

> **Prototype — please read.** This is an early prototype. It runs on a single computer and doesn't yet protect your data the way the finished app will (no encryption, no secure connection). Only use it on a trusted machine, and only with videos of climbers who have agreed to take part.

This manual grows with the app: each development stage adds the features it delivered and a set of **Try it** scenarios you can follow to see them working. See the [implementation plan](../sys_eng/implementation_plan.md) for the stages.

## What you can do now

*Stage 2 (walls and problems).* You can create an account, describe your climbing and body, and delete your account with all its data. You can also photograph a wall or boulder, pick a problem by hold colour, fix the holds Spotter found, tag holds by hand outdoors, mark start and top holds, and set the wall's scale and angle. Video analysis arrives in the next stages.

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

### Problems and the hold editor

On a wall's page, give a new problem a name and choose a **Hold colour**. Choose **No colour: tag holds by hand** for outdoor rock or unmarked walls. Select **Create problem** to open the hold editor.

- **Detect holds** (colour problems only) finds the holds of that colour and outlines them in orange. Detection isn't perfect, so check the result and fix it.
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

## Known limitations

- Prototype only: run on a trusted machine, with consenting test climbers.
- No video analysis yet.
- Each wall is one photo; a wall too big for one photo has to be split into several walls.
- Hold detection uses colour only: similar colours, strong shadows and chalky or multicoloured holds confuse it, so check and fix the result.
- Scale and angle are entered by you; automatic estimates come later.
- Zooming the photo relies on your browser's own zoom.
- No password reset by email; the person running the prototype resets passwords.
- Videos will be uploaded from your computer through the browser; there is no phone app yet.
