import { memo } from '@lynx-js/react';

import gameOverSrc from '../../assets/sprites/game-over.png';
import medalBronze from '../../assets/sprites/medals/medal-bronze.png';
import medalGold from '../../assets/sprites/medals/medal-gold.png';
import medalPlatinum from '../../assets/sprites/medals/medal-platinum.png';
import medalSilver from '../../assets/sprites/medals/medal-silver.png';
import { CANVAS_HEIGHT, PIXEL_ART } from '../constants.js';
import { medalForScore } from '../game/engine.js';
import type { Medal } from '../types.js';

const IMG_W = 226;
const IMG_H = 158;
const MEDAL_SIZE = 44;

const MEDAL_SPRITES: Record<Medal, string> = {
  bronze: medalBronze,
  silver: medalSilver,
  gold: medalGold,
  platinum: medalPlatinum,
};

const CONTAINER_STYLE = {
  position: 'absolute' as const,
  top: `${CANVAS_HEIGHT / 2 - IMG_H}px`,
  left: '0px',
  width: '100%',
  zIndex: 5,
  display: 'flex' as const,
  justifyContent: 'center' as const,
};

const CARD_STYLE = { width: `${IMG_W}px`, height: `${IMG_H}px`, position: 'relative' as const };

const CARD_IMAGE_STYLE = {
  ...PIXEL_ART,
  position: 'absolute' as const,
  top: '0px',
  left: '0px',
  width: `${IMG_W}px`,
  height: `${IMG_H}px`,
};

const MEDAL_STYLE = {
  ...PIXEL_ART,
  position: 'absolute' as const,
  top: '88px',
  left: '24px',
  width: `${MEDAL_SIZE}px`,
  height: `${MEDAL_SIZE}px`,
};

const SCORE_VALUE_STYLE = {
  position: 'absolute' as const,
  top: '60px',
  left: '138px',
  color: '#ffffff',
  fontSize: '13px',
  fontWeight: 'bold' as const,
};

const BEST_VALUE_STYLE = {
  position: 'absolute' as const,
  top: '100px',
  left: '138px',
  color: '#ffffff',
  fontSize: '13px',
  fontWeight: 'bold' as const,
};

const NEW_BADGE_STYLE = {
  position: 'absolute' as const,
  top: '100px',
  left: '168px',
  color: '#fbb025',
  fontSize: '10px',
  fontWeight: 'bold' as const,
};

interface GameOverScreenProps {
  visible: boolean;
  score: number;
  bestScore: number;
  newBest: boolean;
}

const GameOverScreen = memo(function GameOverScreen({ visible, score, bestScore, newBest }: GameOverScreenProps) {
  if (!visible) return null;

  const medal = medalForScore(score);

  return (
    <view style={CONTAINER_STYLE}>
      <view style={CARD_STYLE}>
        <image src={gameOverSrc} style={CARD_IMAGE_STYLE} />
        {medal ? <image src={MEDAL_SPRITES[medal]} style={MEDAL_STYLE} /> : null}
        <text style={SCORE_VALUE_STYLE}>{score}</text>
        <text style={BEST_VALUE_STYLE}>{bestScore}</text>
        {newBest ? <text style={NEW_BADGE_STYLE}>NEW</text> : null}
      </view>
    </view>
  );
});

export default GameOverScreen;
