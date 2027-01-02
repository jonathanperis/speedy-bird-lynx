import {
  runOnBackground,
  runOnMainThread,
  useCallback,
  useEffect,
  useMainThreadRef,
  useRef,
  useState,
} from '@lynx-js/react';
import type { LayoutChangeEvent, MainThread } from '@lynx-js/types';

import { BIRD_H, BIRD_W, BIRD_X, PIPE_GAP, PIPE_H, PIPE_POOL_SIZE, STALL_PAUSE_MS } from '../constants.js';
import type { HudSummary } from '../game/announcements.js';
import { announcementFor } from '../game/announcements.js';
import { consumeElapsed, createGame, fitViewport, isIdle, stepInPlace, tap } from '../game/engine.js' with {
  runtime: 'shared',
};
import type { GameSnapshot, Viewport } from '../game/engine.js';
import { DEFAULT_PREFERENCES, parsePreferences, serializePreferences } from '../game/preferences.js';
import { getHostBridge, HOST_PAUSE_EVENT, HOST_RESUME_EVENT, HOST_TAP_EVENT } from '../platform/host.js';
import type { SoundName } from '../types.js';
import { STATE_PLAY, STATE_READY } from '../types.js';

/** Discrete state rendered by React. Per-frame motion never goes through React. */
export type Hud = HudSummary;

/** Main-thread controller created once by `start`; all mutable game state lives in its closure. */
interface Controller {
  tap(): void;
  pause(): void;
  resume(): void;
  setBest(bestScore: number): void;
  stop(): void;
}

interface FrameScheduler {
  requestAnimationFrame?: (callback: () => void) => number;
  cancelAnimationFrame?: (handle: number) => void;
}

export function useGame() {
  const rootRef = useMainThreadRef<MainThread.Element | null>(null);
  const controllerRef = useMainThreadRef<Controller | null>(null);
  // Taps that arrive before the controller exists (the first frames after launch).
  const pendingTapRef = useMainThreadRef(false);
  const savedBest = useRef(DEFAULT_PREFERENCES.bestScore);
  const lastHud = useRef<Hud | null>(null);
  const [hud, setHud] = useState<Hud>({
    gameState: STATE_READY,
    score: 0,
    bestScore: 0,
    newBest: false,
    paused: false,
  });
  const [viewport, setViewport] = useState<Viewport>({ scale: 1, x: 0, y: 0 });

  // Background thread: play sounds, persist a new best score, and update the HUD.
  // Sound-only events (such as mid-run flaps) pass `next = null` to skip React reconciliation
  // and `reportHud` JSON serialization when no HUD field changed.
  const onGameEvent = (next: Hud | null, sounds: SoundName[]) => {
    const bridge = getHostBridge();
    for (const sound of sounds) bridge?.play(sound);
    if (!next) return;
    if (next.bestScore > savedBest.current) {
      savedBest.current = next.bestScore;
      bridge?.savePreferences(serializePreferences({ version: 1, bestScore: next.bestScore }));
    }
    const announcement = announcementFor(lastHud.current, next);
    if (announcement) bridge?.announce?.(announcement);
    bridge?.reportHud?.(JSON.stringify(next));
    lastHud.current = next;
    setHud(next);
  };

  // Main thread: build the controller that owns the simulation, the frame loop, and rendering.
  const start = (seed: number) => {
    'main thread';
    const root = rootRef.current;
    if (controllerRef.current || !root) return;

    const find = (id: string) => root.querySelector(`#${id}`);
    const bird = find('bird');
    const birdFrames = [0, 1, 2, 3].map((index) => find(`bird-frame-${index}`));
    const background = find('background');
    const ground = find('ground');
    const slots = Array.from({ length: PIPE_POOL_SIZE }, (_, index) => ({
      root: find(`pipe-${index}`),
      top: find(`pipe-${index}-top`),
      bottom: find(`pipe-${index}-bottom`),
      pipeId: -1,
      x: Number.NaN,
      visible: false,
    }));

    // Lynx 4.1 exposes requestAnimationFrame on the main-thread `lynx` object; newer
    // runtimes also provide it globally. A timer keeps the loop alive anywhere else.
    // Capture the functions once: they must keep working even if globals change later.
    const lynxApi = typeof lynx === 'undefined' ? undefined : (lynx as unknown as FrameScheduler);
    const globalApi = globalThis as FrameScheduler;
    const source =
      typeof lynxApi?.requestAnimationFrame === 'function'
        ? lynxApi
        : typeof globalApi.requestAnimationFrame === 'function'
          ? globalApi
          : undefined;
    const nativeRequest = source?.requestAnimationFrame?.bind(source);
    const nativeCancel = source?.cancelAnimationFrame?.bind(source);
    const timerRequest = setTimeout;
    const timerCancel = clearTimeout;
    const requestFrame = (callback: () => void): number =>
      nativeRequest ? nativeRequest(callback) : (timerRequest(callback, 16) as unknown as number);
    const cancelFrame = (handle: number) => {
      if (nativeRequest) nativeCancel?.(handle);
      else timerCancel(handle as unknown as ReturnType<typeof setTimeout>);
    };

    const showPipeStyle = { display: 'flex', transform: '' };
    const NO_SOUNDS: SoundName[] = [];
    const BIRD_LEFT = BIRD_X - BIRD_W / 2;
    const BIRD_HALF_H = BIRD_H / 2;
    // Quantize rendered coordinates to 0.01px so identical sub-hundredth positions skip
    // style writes and IEEE-754 tails never bloat CSS transform strings.
    const quantize = (value: number) => Math.round(value * 100);

    let game: GameSnapshot = createGame(seed, 0);
    const clock = { accumulator: 0 };
    const frameSounds: SoundName[] = [];
    let handle = 0;
    let lastTime = 0;
    let paused = false;

    let lastBirdY = Number.NaN;
    let lastBirdRot = Number.NaN;
    let lastBirdFrame = -1;
    let lastBgX = Number.NaN;
    let lastGroundX = Number.NaN;
    let activeSlotMask = 0;

    let hasPublished = false;
    let pubState = game.gameState;
    let pubScore = game.score;
    let pubBest = game.bestScore;
    let pubNewBest = game.newBest;
    let pubPaused = paused;

    const render = () => {
      const birdY = quantize(game.birdY - BIRD_HALF_H);
      const birdRot = quantize(game.birdRotation);
      if (bird && (birdY !== lastBirdY || birdRot !== lastBirdRot)) {
        lastBirdY = birdY;
        lastBirdRot = birdRot;
        bird.setStyleProperty('transform', `translate(${BIRD_LEFT}px, ${birdY / 100}px) rotate(${birdRot / 100}deg)`);
      }

      const birdFrame = game.birdFrame;
      if (birdFrame !== lastBirdFrame) {
        if (lastBirdFrame === -1) {
          for (let index = 0; index < birdFrames.length; index++) {
            birdFrames[index]?.setStyleProperty('opacity', index === birdFrame ? '1' : '0');
          }
        } else {
          birdFrames[lastBirdFrame]?.setStyleProperty('opacity', '0');
          birdFrames[birdFrame]?.setStyleProperty('opacity', '1');
        }
        lastBirdFrame = birdFrame;
      }

      const bgX = quantize(game.bgX);
      if (background && bgX !== lastBgX) {
        lastBgX = bgX;
        background.setStyleProperty('transform', `translateX(${bgX / 100}px)`);
      }

      const groundX = quantize(game.groundX);
      if (ground && groundX !== lastGroundX) {
        lastGroundX = groundX;
        ground.setStyleProperty('transform', `translateX(${groundX / 100}px)`);
      }

      const pipes = game.pipes;
      if (pipes.length === 0 && activeSlotMask === 0) return;

      // Pipe ids are sequential and at most three are alive, so id % pool never collides.
      let liveMask = 0;
      for (let i = 0; i < pipes.length; i++) {
        const pipe = pipes[i];
        if (!pipe) continue;
        const slotIndex = pipe.id % PIPE_POOL_SIZE;
        const slot = slots[slotIndex];
        if (!slot) continue;
        liveMask |= 1 << slotIndex;
        if (slot.pipeId !== pipe.id) {
          slot.pipeId = pipe.id;
          slot.top?.setStyleProperty('transform', `translateY(${pipe.y}px)`);
          slot.bottom?.setStyleProperty('transform', `translateY(${pipe.y + PIPE_H + PIPE_GAP}px)`);
        }
        const pipeX = quantize(pipe.x);
        if (!slot.visible) {
          slot.visible = true;
          slot.x = pipeX;
          showPipeStyle.transform = `translateX(${pipeX / 100}px)`;
          slot.root?.setStyleProperties(showPipeStyle);
        } else if (pipeX !== slot.x) {
          slot.x = pipeX;
          slot.root?.setStyleProperty('transform', `translateX(${pipeX / 100}px)`);
        }
      }

      const staleMask = activeSlotMask & ~liveMask;
      if (staleMask !== 0) {
        for (let index = 0; index < PIPE_POOL_SIZE; index++) {
          if ((staleMask & (1 << index)) === 0) continue;
          const slot = slots[index];
          if (!slot) continue;
          slot.pipeId = -1;
          slot.visible = false;
          slot.x = Number.NaN;
          slot.root?.setStyleProperty('display', 'none');
        }
      }
      activeSlotMask = liveMask;
    };

    const publish = (sounds: SoundName[]) => {
      const changed =
        !hasPublished ||
        pubState !== game.gameState ||
        pubScore !== game.score ||
        pubBest !== game.bestScore ||
        pubNewBest !== game.newBest ||
        pubPaused !== paused;
      if (!changed && sounds.length === 0) return;
      const payload = sounds.length > 0 ? sounds.slice() : [];
      if (!changed) {
        void runOnBackground(onGameEvent)(null, payload);
        return;
      }
      hasPublished = true;
      pubState = game.gameState;
      pubScore = game.score;
      pubBest = game.bestScore;
      pubNewBest = game.newBest;
      pubPaused = paused;
      const next: Hud = {
        gameState: pubState,
        score: pubScore,
        bestScore: pubBest,
        newBest: pubNewBest,
        paused: pubPaused,
      };
      void runOnBackground(onGameEvent)(next, payload);
    };

    // #region frame-loop
    const frame = () => {
      handle = 0;
      if (paused) return;
      const now = Date.now();
      const elapsed = now - lastTime;
      lastTime = now;
      if (game.gameState === STATE_PLAY && elapsed >= STALL_PAUSE_MS) {
        paused = true;
        publish(NO_SOUNDS);
        return;
      }
      const steps = consumeElapsed(clock, elapsed);
      if (steps > 0) {
        frameSounds.length = 0;
        for (let index = 0; index < steps; index++) {
          if (!stepInPlace(game, frameSounds)) break;
        }
        render();
        publish(frameSounds);
      }
      // Stop the loop once nothing can change until the next tap.
      if (!isIdle(game)) handle = requestFrame(frame);
    };
    // #endregion frame-loop

    const wake = () => {
      if (handle || paused || isIdle(game)) return;
      lastTime = Date.now();
      clock.accumulator = 0;
      handle = requestFrame(frame);
    };

    const halt = () => {
      if (handle) cancelFrame(handle);
      handle = 0;
    };

    controllerRef.current = {
      tap() {
        if (paused) {
          paused = false;
          publish(NO_SOUNDS);
          wake();
          return;
        }
        const transition = tap(game);
        if (transition.state === game) return;
        const stateChanged = transition.state.gameState !== game.gameState;
        game = transition.state;
        // Start each new run or restart with a clean step clock instead of inheriting
        // leftover sub-step accumulator jitter from the idle hover loop.
        if (stateChanged) {
          lastTime = Date.now();
          clock.accumulator = 0;
        }
        render();
        publish(transition.sounds);
        wake();
      },
      // Called when the host goes to the background. Only a run in progress shows the
      // paused overlay; the ready and game-over screens simply stop animating.
      pause() {
        halt();
        if (game.gameState === STATE_PLAY && !paused) {
          paused = true;
          publish(NO_SOUNDS);
        }
      },
      resume() {
        if (!paused) wake();
      },
      setBest(bestScore: number) {
        if (bestScore <= game.bestScore) return;
        game.bestScore = bestScore;
        publish(NO_SOUNDS);
      },
      stop() {
        halt();
        paused = true;
      },
    };

    render();
    publish(NO_SOUNDS);
    wake();
    if (pendingTapRef.current) {
      pendingTapRef.current = false;
      controllerRef.current.tap();
    }
  };

  const handleTap = () => {
    'main thread';
    if (controllerRef.current) controllerRef.current.tap();
    else pendingTapRef.current = true;
  };
  const pauseOnMain = () => {
    'main thread';
    controllerRef.current?.pause();
  };
  const resumeOnMain = () => {
    'main thread';
    controllerRef.current?.resume();
  };
  const setBestOnMain = (bestScore: number) => {
    'main thread';
    controllerRef.current?.setBest(bestScore);
  };
  const stopOnMain = () => {
    'main thread';
    controllerRef.current?.stop();
    controllerRef.current = null;
  };

  // Start once after the first render (the main-thread refs are bound by then), load the
  // saved best score, and listen for host lifecycle and keyboard events. Effects only run
  // on the background thread.
  useEffect(() => {
    void runOnMainThread(start)(Date.now() >>> 0);
    const bridge = getHostBridge();
    bridge?.loadPreferences((value) => {
      const { bestScore } = parsePreferences(value);
      savedBest.current = Math.max(savedBest.current, bestScore);
      void runOnMainThread(setBestOnMain)(bestScore);
    });

    const onPause = () => {
      getHostBridge()?.stopAudio();
      void runOnMainThread(pauseOnMain)();
    };
    const onResume = () => void runOnMainThread(resumeOnMain)();
    const onHostTap = () => void runOnMainThread(handleTap)();
    const events = lynx.getJSModule('GlobalEventEmitter');
    events.addListener(HOST_PAUSE_EVENT, onPause);
    events.addListener(HOST_RESUME_EVENT, onResume);
    events.addListener(HOST_TAP_EVENT, onHostTap);

    return () => {
      events.removeListener(HOST_PAUSE_EVENT, onPause);
      events.removeListener(HOST_RESUME_EVENT, onResume);
      events.removeListener(HOST_TAP_EVENT, onHostTap);
      void runOnMainThread(stopOnMain)();
      bridge?.stopAudio();
    };
  }, []);

  const onLayout = useCallback((event: LayoutChangeEvent) => {
    const { width, height } = event.detail;
    if (!Number.isFinite(width) || !Number.isFinite(height) || width <= 0 || height <= 0) return;
    const next = fitViewport(width, height);
    setViewport((prev) => (prev.scale === next.scale && prev.x === next.x && prev.y === next.y ? prev : next));
  }, []);

  return { rootRef, handleTap, hud, viewport, onLayout };
}
