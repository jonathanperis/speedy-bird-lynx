import { memo } from '@lynx-js/react';

import getReadySrc from '../../assets/sprites/get-ready.png';
import { CANVAS_HEIGHT, PIXEL_ART } from '../constants.js';

const IMG_W = 174;
const IMG_H = 160;

const CONTAINER_STYLE = {
  position: 'absolute' as const,
  top: `${CANVAS_HEIGHT / 2 - IMG_H}px`,
  left: '0px',
  width: '100%',
  zIndex: 5,
  display: 'flex' as const,
  justifyContent: 'center' as const,
};

const IMAGE_STYLE = { ...PIXEL_ART, width: `${IMG_W}px`, height: `${IMG_H}px` };

interface GetReadyScreenProps {
  visible: boolean;
}

const GetReadyScreen = memo(function GetReadyScreen({ visible }: GetReadyScreenProps) {
  if (!visible) return null;

  return (
    <view style={CONTAINER_STYLE}>
      <image src={getReadySrc} style={IMAGE_STYLE} />
    </view>
  );
});

export default GetReadyScreen;
