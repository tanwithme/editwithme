/** A small, transparent, frame-driven accent. Keep footage in the edit. */
import React from "react";
import {
  AbsoluteFill, Composition, Easing, interpolate,
  registerRoot, useCurrentFrame, useVideoConfig
} from "remotion";

const clamp = {extrapolateLeft: "clamp", extrapolateRight: "clamp"};

function Accent({ink, weight, kind}) {
  const frame = useCurrentFrame();
  const {durationInFrames} = useVideoConfig();
  const t = frame / (durationInFrames - 1);
  const show = interpolate(t, [0, 0.14, 0.8, 1], [0, 1, 1, 0], clamp);
  const reach = interpolate(t, [0, 0.48], [0.015, 1], {
    ...clamp, easing: Easing.bezier(0.1, 0.68, 0.3, 1)
  });
  const rest = interpolate(t, [0.69, 1], [0, 1], clamp);
  // SVG coordinates and the viewBox are fixed. The timeline places the whole plate.
  return (
    <AbsoluteFill style={{opacity: show}}>
      <svg viewBox="0 0 400 400" width="100%" height="100%" fill="none"
           stroke={ink} strokeWidth={weight} strokeLinecap="round">
        {kind === "ring" ?
          <path d="M 280 55 C 69 4, -48 297, 137 349 C 330 407, 457 112, 257 65 C 217 55, 161 69, 141 85"
            pathLength="1" strokeDasharray="1" strokeDashoffset={1 - reach + rest} /> :
          [-38, 0, 38].map((angle, i) =>
            <path key={angle} transform={"rotate(" + angle + " 44 200)"}
              d={"M " + (120 + rest * 70) + " 200 L " + (126 + reach * (i === 1 ? 203 : 145)) + " 200"} />
          )}
      </svg>
    </AbsoluteFill>
  );
}

function Root() {
  return <Composition id="Accent" component={Accent}
    width={512} height={512} fps={24} durationInFrames={24}
    defaultProps={{ink: "#ffdf76", weight: 14, kind: "rays", frames: 24, fps: 24, size: 512}}
    calculateMetadata={({props}) => {
      const {ink, weight, kind, frames, fps, size} = props;
      if (!/^#[a-fA-F0-9]{6}$/.test(ink) || !["ring","rays"].includes(kind) ||
          ![frames, fps, size, weight].every(Number.isInteger) || frames < 3 || frames > 600 ||
          fps < 1 || fps > 120 || size < 64 || size > 2048 || size % 2 || weight < 1 || weight > 28) {
        throw new Error("Check ink, kind, frames, fps, size and weight in the accent props.");
      }
      return {durationInFrames: frames, fps, width: size, height: size};
    }}
  />;
}

registerRoot(Root);
