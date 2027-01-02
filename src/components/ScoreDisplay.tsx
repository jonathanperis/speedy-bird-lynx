import { memo } from '@lynx-js/react';

import digit0 from '../../assets/sprites/digits/digit-0.png';
import digit1 from '../../assets/sprites/digits/digit-1.png';
import digit2 from '../../assets/sprites/digits/digit-2.png';
import digit3 from '../../assets/sprites/digits/digit-3.png';
import digit4 from '../../assets/sprites/digits/digit-4.png';
import digit5 from '../../assets/sprites/digits/digit-5.png';
import digit6 from '../../assets/sprites/digits/digit-6.png';
import digit7 from '../../assets/sprites/digits/digit-7.png';
import digit8 from '../../assets/sprites/digits/digit-8.png';
import digit9 from '../../assets/sprites/digits/digit-9.png';
import { PIXEL_ART } from '../constants.js';

const DIGIT_SPRITES = [digit0, digit1, digit2, digit3, digit4, digit5, digit6, digit7, digit8, digit9];

const DIGIT_W = 18;
const DIGIT_H = 27;
const DIGIT_GAP = 2;

const CONTAINER_STYLE = {
  position: 'absolute' as const,
  top: '60px',
  left: '0px',
  width: '100%',
  zIndex: 4,
  display: 'flex' as const,
  flexDirection: 'row' as const,
  justifyContent: 'center' as const,
};

const FIRST_DIGIT_STYLE = {
  ...PIXEL_ART,
  width: `${DIGIT_W}px`,
  height: `${DIGIT_H}px`,
  marginLeft: '0px',
};

const NEXT_DIGIT_STYLE = {
  ...PIXEL_ART,
  width: `${DIGIT_W}px`,
  height: `${DIGIT_H}px`,
  marginLeft: `${DIGIT_GAP}px`,
};

interface ScoreDisplayProps {
  score: number;
  visible: boolean;
}

const ScoreDisplay = memo(function ScoreDisplay({ score, visible }: ScoreDisplayProps) {
  if (!visible) return null;

  const text = String(score);
  const digits: number[] = new Array(text.length);
  for (let i = 0; i < text.length; i++) digits[i] = text.charCodeAt(i) - 48;

  return (
    <view style={CONTAINER_STYLE}>
      {digits.map((digit, index) => (
        <image key={index} src={DIGIT_SPRITES[digit]} style={index > 0 ? NEXT_DIGIT_STYLE : FIRST_DIGIT_STYLE} />
      ))}
    </view>
  );
});

export default ScoreDisplay;
