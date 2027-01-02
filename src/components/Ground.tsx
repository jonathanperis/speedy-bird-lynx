import { memo } from '@lynx-js/react';

import groundSrc from '../../assets/sprites/ground.png';
import { CANVAS_HEIGHT, GROUND_COLOR, GROUND_H, GROUND_TILE_H, GROUND_W, PIXEL_ART } from '../constants.js';

// Three tiles (672px) cover the 400px playfield plus one 112px wrap cycle with 160px to spare.
const TILES = [0, 1, 2];

const CONTAINER_STYLE = {
  position: 'absolute' as const,
  top: `${CANVAS_HEIGHT - GROUND_H}px`,
  left: '0px',
  width: `${GROUND_W * TILES.length}px`,
  height: `${GROUND_H}px`,
  zIndex: 3,
  display: 'flex' as const,
  flexDirection: 'row' as const,
  alignItems: 'flex-start' as const,
  // The sprite is shorter than the ground band; its sand color continues below it.
  backgroundColor: GROUND_COLOR,
};

// Overlap by one pixel so fractional scaling never shows a seam between tiles.
const TILE_STYLE = { ...PIXEL_ART, width: `${GROUND_W + 1}px`, height: `${GROUND_TILE_H}px`, marginRight: '-1px' };

/** Scrolling ground tiles; the main-thread loop moves them in step with the pipes. */
const Ground = memo(function Ground() {
  return (
    <view id="ground" style={CONTAINER_STYLE}>
      {TILES.map((tile) => (
        <image key={tile} src={groundSrc} style={TILE_STYLE} />
      ))}
    </view>
  );
});

export default Ground;
