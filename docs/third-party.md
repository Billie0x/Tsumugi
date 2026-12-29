# Third-party software

The GPL in `LICENSE` covers the code in this repository. The packages in Releases also hold libraries and resource files taken from Apple's iOS 17.7.2 and iPadOS 17.7.12, changed so they load on older versions, and a JavaScript engine built from WebKit's public source. They belong to Apple and the other owners below, and Tsumugi's license gives you no rights to them. Tsumugi isn't made or approved by Apple.

| Files in `/usr/lib/tsumugi` | From | Terms |
| --- | --- | --- |
| `TsumugiJavaScriptCore` | [WebKit](https://github.com/WebKit/WebKit/tree/WebKit-7618.3.11.13.3) and Tsumugi's changes in [scripts/engine](../scripts/engine) | LGPL 2.1 for the parts that come from KJS, BSD for most of the rest |
| `TsumugiWebCore`, `TsumugiWebKit`, `TsumugiWebKitLegacy`, `TsumugiWebInspector`, `TsumugiWebGPU` and WebCore's resource files | [WebKit](https://github.com/WebKit/WebKit) | LGPL 2.1 for the parts that come from KHTML and KJS, BSD for most of the rest. Apple's builds also hold code that Apple hasn't published. |
| `TsumugiANGLE` | [ANGLE](https://chromium.googlesource.com/angle/angle) | [BSD](https://github.com/WebKit/WebKit/blob/main/Source/ThirdParty/ANGLE/LICENSE) |
| `TsumugiWebRTC` | [WebRTC](https://webrtc.org) | [BSD](https://github.com/WebKit/WebKit/blob/main/Source/ThirdParty/libwebrtc/Source/webrtc/LICENSE) |
| `TsumugiBrowserEngineCore` | iOS | Apple's |

The LGPL is in [licenses/LGPL-2.1.txt](licenses/LGPL-2.1.txt). Apple publishes the source of WebKit's open parts for each iOS version at [opensource.apple.com](https://opensource.apple.com/releases/) and in the [WebKit repository](https://github.com/WebKit/WebKit/tags). The changes Tsumugi makes to the libraries are in `scripts/converter`, `scripts/fixes` and `scripts/engine`, and `scripts/libraries.sh` repeats them.

The LGPL lets you replace the engine with a changed one. [scripts/engine](../scripts/engine) has everything that is needed to build it, and `TsumugiJavaScriptCore.dylib` in the folders `14` and `16` of `/usr/lib/tsumugi` is the file to replace.

`TsumugiWebCore`, `TsumugiWebKit` and `TsumugiANGLE` also hold newer code from WebKit's and ANGLE's public repositories: the fixes in [scripts/fixes](../scripts/fixes). The patches there have the license of the file they change.
