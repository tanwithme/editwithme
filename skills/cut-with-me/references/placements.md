# Protect what the viewer needs to see

Choose the viewing surface before picking margins. A full-screen Reel, an ad with a button, its feed crop, the profile thumbnail, a story and a video embedded on a website can all cover different parts of the same file.

## Get the guide right

1. Use the current placement preview, supplied overlay or official template for the format, locale and interface. Record the source, version or date in the project. With no guide, make a provisional review layout and label the missing check. Do not certify guessed margins.
2. Map the guide to the **visible crop**. For a 1080 × 1920 guide with an illustrative safe rectangle from (108, 192) to (918, 1440), divide each x by 1080 and each y by 1920. The result is `[0.10, 0.10, 0.85, 0.75]`. These numbers illustrate the math only. On a different aspect ratio, first remap the actual crop and offsets.
3. Use an inner rectangle for irregular masks, and additional protected boxes for controls, faces, hands, evidence and required marks. For a moving person, give each interval its own box. A path between two safe anchors can still cross a control.
4. Check the **painted** text including strokes and accents. Check dense phrases, numbers, ascenders, descenders, long names, the first and last frame of each state, moving backgrounds, contrast and reading time. Recompose phrases before shrinking them. Preserve requested line breaks. Check the exact font and script support.
5. Review the clean export beside the guide copy at the target viewing size. Test any cover separately. The tool checks declared regions. It cannot detect every occlusion or a platform UI update. A player-rendered SRT or a native caption track has its own placement.

### Working starting points

These are editorial starting points. Match the live technical specification before export. Paid guidance applies to the named paid placement. Refresh current limits, safe masks, rights, eligibility and metrics whenever they matter.

| Surface | First check | Source to refresh |
|---|---|---|
| Instagram and Facebook Reels | Try 9:16 full-screen. Inspect the opening under controls and description, the grid and feed crop, and the ad button when relevant. Keep useful sound and a readable muted entry. | [Meta Reels ads](https://www.facebook.com/business/ads/facebook-instagram-reels-ads/) and [Meta placement lesson](https://business.facebook.com/business/learn/video/reels-best-practices?locale=en_GB) |
| TikTok in-feed | Start with a recognizable action. Check the right rail, bottom caption, add-ons and language direction. Caption length and anchors can change ad safe areas. | [TikTok in-feed specs and safe-zone files](https://ads.tiktok.com/help/article/tiktok-auction-in-feed-ads?lang=en) |
| YouTube Shorts | Check vertical or square eligibility, exact duration, channel type and music claims. A Short over a minute with an active Content ID claim can be blocked. Check ad layouts separately. | [Shorts eligibility and music](https://support.google.com/youtube/answer/15424877?hl=en) and [Google Ads vertical safe zones](https://support.google.com/google-ads/answer/9128498?hl=en) |
| YouTube long form | Check the title and thumbnail against the opening. Give viewers the proof they came for and a reason to stay after the first answer. Check end-screen obstructions. | [YouTube retention reports](https://support.google.com/youtube/answer/9314415?hl=en) |
| LinkedIn and business feeds | Open on a recognizable decision or result. Test muted viewing and text at feed size. Confirm which aspect and creative version the placement accepts. | [LinkedIn video ad specs](https://business.linkedin.com/advertise/ads/sponsored-content/video-ads/specs) |
| Site, screen or presentation | Check the actual player, autoplay rules, controls, display distance, loop seams, screen dimensions and venue sound. | Player, venue and delivery brief |

YouTube’s [Shorts view-count change](https://support.google.com/youtube/thread/333869549?hl=en&msgid=359267356) illustrates why a start, a repeat play and an engaged view should not be treated as interchangeable.

## Captions and sensory safety

Caption meaningful sounds and speaker changes as well as speech. Preserve the language used and avoid inventing inaudible words. Check final timing after every ripple edit. Offer an accessible text alternative when the essential information is purely visual. See [W3C guidance on prerecorded captions](https://www.w3.org/WAI/WCAG22/Understanding/captions-prerecorded).

Avoid unnecessary flashes, abrupt loudness jumps and hard-to-read bursts. Check rapid alternation across a loop boundary. If a delivery requires formal flash, loudness or accessibility testing, use a suitable test and report its actual coverage. A contact sheet or successful encode cannot establish compliance.
