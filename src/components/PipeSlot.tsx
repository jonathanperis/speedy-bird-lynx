import { memo } from '@lynx-js/react';

import pipeBottomMouth from '../../assets/sprites/pipes/pipe-bottom-mouth.png';
import pipeBody from '../../assets/sprites/pipes/pipe-top.png';
import pipeTopMouth from '../../assets/sprites/pipes/pipe-top-mouth.png';
import { CANVAS_HEIGHT, GROUND_H, PIPE_GAP, PIPE_H, PIPE_MAX_Y, PIPE_MIN_Y, PIPE_W, PIXEL_ART } from '../constants.js';

// Source tiles are 26x25; scale them to the pipe width.
const TILE_H = Math.round(25 * (PIPE_W / 26));
// Upper body extends past y = -350px (supports screens taller than 2.75:1 aspect ratio).
const TOP_BODY_COUNT = Math.ceil((PIPE_MAX_Y + PIPE_H - TILE_H + 350) / TILE_H);
// Lower body only needs to clear the opaque ground edge (playfield is bottom-anchored).
const MAX_BOTTOM_VISIBLE = CANVAS_HEIGHT - GROUND_H - (PIPE_MIN_Y + PIPE_H + PIPE_GAP) - TILE_H;
const BOTTOM_BODY_COUNT = Math.ceil(MAX_BOTTOM_VISIBLE / TILE_H) + 1;

const tileStyle = (top: number, height = TILE_H) => ({
  ...PIXEL_ART,
  position: 'absolute' as const,
  top: `${top}px`,
  left: '0px',
  width: `${PIPE_W}px`,
  height: `${height}px`,
});

const SLOT_STYLE = {
  position: 'absolute' as const,
  top: '0px',
  left: '0px',
  width: `${PIPE_W}px`,
  height: '100%',
  zIndex: 1,
  display: 'none' as const,
};

const BODY_GROUP_STYLE = {
  position: 'absolute' as const,
  top: '0px',
  left: '0px',
  width: `${PIPE_W}px`,
};

// The extra pixel hides seams between scaled tiles.
const TOP_TILE_STYLES = Array.from({ length: TOP_BODY_COUNT }, (_, tile) =>
  tileStyle(PIPE_H - TILE_H * (tile + 2), TILE_H + 1),
);
const BOTTOM_TILE_STYLES = Array.from({ length: BOTTOM_BODY_COUNT }, (_, tile) =>
  tileStyle(TILE_H * (tile + 1), TILE_H + 1),
);
const TOP_MOUTH_STYLE = tileStyle(PIPE_H - TILE_H);
const BOTTOM_MOUTH_STYLE = tileStyle(0);

interface PipeSlotProps {
  index: number;
}

/**
 * One reusable pipe pair. The main-thread loop assigns pipes to slots, positions the
 * upper body at the pipe's y and the lower body below the gap, and scrolls the slot.
 * Coordinates inside each body are relative to its collision edge.
 */
const PipeSlot = memo(function PipeSlot({ index }: PipeSlotProps) {
  return (
    <view id={`pipe-${index}`} style={SLOT_STYLE}>
      {/* Upper pipe: its mouth ends at y + PIPE_H, the body extends upward. */}
      <view id={`pipe-${index}-top`} style={BODY_GROUP_STYLE}>
        {TOP_TILE_STYLES.map((style, tile) => (
          <image key={tile} src={pipeBody} style={style} />
        ))}
        <image src={pipeTopMouth} style={TOP_MOUTH_STYLE} />
      </view>

      {/* Lower pipe: its mouth starts at the bottom of the gap, the body extends downward. */}
      <view id={`pipe-${index}-bottom`} style={BODY_GROUP_STYLE}>
        <image src={pipeBottomMouth} style={BOTTOM_MOUTH_STYLE} />
        {BOTTOM_TILE_STYLES.map((style, tile) => (
          <image key={tile} src={pipeBody} style={style} />
        ))}
      </view>
    </view>
  );
});

export default PipeSlot;
