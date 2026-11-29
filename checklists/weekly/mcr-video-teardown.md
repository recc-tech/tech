---
title: MCR Video Teardown ({{ date | date('dddd, MMMM Do') }})
assignees: recc-tech
labels: checklist, mcr_video_teardown_checklist
---

> [!IMPORTANT]
> Pay special attention to tasks that have been completed automatically by the teardown script.

- The video is correctly uploaded to Vimeo.
    - [ ] The video is named `{{ date | date('YYYY-MM-DD') }} | Series | Title`, where `Series` is the message series and `Title` is the title of today's message.
    - [ ] The video thumbnail is the pre-stream title loop.
- The vMix MultiCorder recording is correctly uploaded to Google Drive ([more details](https://github.com/recc-tech/tech/wiki/vMix-MultiCorder-Settings#after-the-service)).
    - [ ] The recording (in [file://D:/Users/Tech/Documents/vMixStorage](Documents/vMixStorage)) has been trimmed and uploaded to Google Drive.
    - [ ] The file on Google Drive has been shared with David.
    - [ ] Last week's recording on Google Drive has been deleted.
- Outdated assets have been handled.
    - [ ] Outdated files were deleted from Planning Center ([more details](https://github.com/recc-tech/tech/wiki/Deleting-Outdated-Assets-on-Planning-Center-Online)).
- [ ] The visuals computer, sound computer, and kids laptop have all been updated.
- [ ] The kids laptop is charging.
- [ ] Everything is turned off (all computers, both monitors, the NDI controller, the speakers, and the cameras).

Once everything is done, close this issue and shut down (or update and shut down) this computer.
