import { memo } from '@lynx-js/react';

const OVERLAY_STYLE = {
  position: 'absolute' as const,
  top: '0px',
  left: '0px',
  width: '100%',
  height: '100%',
  backgroundColor: 'rgba(4, 17, 30, 0.55)',
  display: 'flex' as const,
  flexDirection: 'column' as const,
  alignItems: 'center' as const,
  justifyContent: 'center' as const,
};

const TITLE_STYLE = { color: '#ffffff', fontSize: '28px', fontWeight: 'bold' as const, letterSpacing: '3px' };
const SUBTITLE_STYLE = { color: '#ffffff', fontSize: '14px', marginTop: '8px' };

interface PausedOverlayProps {
  visible: boolean;
}

/** Shown when the host app is backgrounded mid-run; the next tap resumes. */
const PausedOverlay = memo(function PausedOverlay({ visible }: PausedOverlayProps) {
  if (!visible) return null;

  return (
    <view style={OVERLAY_STYLE}>
      <text style={TITLE_STYLE}>PAUSED</text>
      <text style={SUBTITLE_STYLE}>Tap to resume</text>
    </view>
  );
});

export default PausedOverlay;
