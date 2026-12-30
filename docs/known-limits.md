# Known limits

Websites are told they are on iOS 17.7.2 with Safari 17.8.1. A few things that Safari has on that version are off or missing here.

## On every iOS version

- WebAssembly is off until you turn it on in the settings. Some sites that need it show no error and seem to wait forever.
- `OffscreenCanvas` is off.
- `ManagedMediaSource` is off, because it can't play any format on iOS 16. Another user agent doesn't change what a page can do: some sites check more than that.
- Turning Tsumugi off or removing it gives apps the older WebKit. Safari closes right away, and other apps change when you open them again. For every website you open then, it deletes the IndexedDB databases that the newer one has stored, so the website loses that data and may sign you out. Cookies and local storage stay. Cache storage is kept apart for each WebKit and is back when you turn Tsumugi on again. Tested on iOS 16.3.1.
- Tsumugi has no list of apps to skip, and a small part of it runs in every app you installed, even before the app opens a web view. If an app has problems, a tweak that keeps other tweaks out of that app leaves it on iOS's own WebKit.
- After a change in the settings, open pages load again, and text you haven't sent is lost. A page you reached by sending a form doesn't, so that the form isn't sent twice. It gets the new settings when you load it again.
- An app that keeps all its pages in one WebKit process uses the same settings for all of them. A website rule can take something away there but not allow more.
- View transitions, which Safari has from iOS 18, are on because some sites don't open without them. Pages change without the animation, and a script that animates `::view-transition` parts gets an error.

## Up to iOS 16

- WebM files with Opus or Vorbis sound don't play their sound, and Web Audio can't decode them. Sites that check first, such as YouTube, use AAC.
- WebCodecs handles VP8 but not H.264. Ordinary H.264 video does work.
- Page processes can reach the graphics and playback services that iOS normally keeps for another process.
- On iOS 14.8, one WebM test page kept the processor busy even after another page was opened. YouTube doesn't do this. If a device gets warm after a video, close Safari from the app switcher.

## iOS 16 with palera1n

- Pages may crash when they play sound or use the microphone. Dopamine turns off the iOS check that causes this, and palera1n doesn't. Nobody has tried it yet.

## Before iOS 16

- AVIF pictures don't show.
- Passkeys and security keys don't work.

## iPads on iOS 14

- A page can't copy a frame from a streamed video into a canvas.
- On an iPad (6th generation) with iOS 14.8, a page with WebGL sometimes stopped for about five seconds and lost its 3D content. It happened when two WebGL test pages opened one after the other. If 3D content stays away after loading the page again, close Safari from the app switcher and open it again.

## iOS 17

- Tsumugi's own WebKit has only run in Apple's simulator with iOS 17.0.1 there, not on a real device or a later iOS 17. The added functions described below have run on an iPhone with iOS 17.2.
- Some jailbreaks can't load tweaks into the part of WebKit that draws pages. Tsumugi then keeps iOS's own WebKit, and Settings > Tsumugi says so under Enable. It still adds functions that iOS 17.0 to 17.6 may lack, such as `Promise.withResolvers`, which GitHub needs to show commits and releases. Scripts can also use attribute and element names such as `@click`, which iOS 17 otherwise refuses. Pages that need newer CSS, new syntax or these functions inside a worker still don't work. The file `/usr/lib/tsumugi/Blocked` in the jailbreak's folder holds the reason.
- RootHide's Bootstrap is one of them: it loads tweaks into apps, but not into WebKit's own processes. Safari has to be turned on in its app list, or nothing is added there. RootHide Dopamine 3 (iOS 17.0 to 17.3.1) loads them everywhere. Going by its source, Tsumugi can work there, but nobody has tried it yet. After changing the jailbreak, install Tsumugi again.
- Nobody has tried the camera and microphone in web pages yet. They work on iOS 14.8 and 16.
- A video that goes full screen before any of it has loaded stays black, as it does with Apple's own WebKit. Playing it first avoids that.
