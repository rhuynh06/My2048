"""Optional Pygame playback for the shared evaluation runner."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from queue import Empty, Queue
from threading import Event
import math
import time
import os
import warnings

from python_version.helpers.animation import motion, tiles
from python_version.helpers.evaluate import evaluate_agent


COLORS = {
    0: '#cdc1b4', 2: '#eee4da', 4: '#ede0c8', 8: '#f2b179',
    16: '#f59563', 32: '#f67c5f', 64: '#f65e3b', 128: '#edcf72',
    256: '#edcc61', 512: '#edc850', 1024: '#edc53f', 2048: '#edc22e',
}


def load_pygame():
    os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
    try:
        with warnings.catch_warnings():
            warnings.filterwarnings(
                "ignore", message=r"pkg_resources is deprecated as an API",
                category=UserWarning, module=r"pygame\.pkgdata$",
            )
            import pygame
        return pygame
    except ImportError as error:
        raise RuntimeError('Visual evaluation requires pygame: python -m pip install pygame') from error


def evaluate_visual(agent_factory, seeds, *, size=4,
                    title='2048 evaluation', speed=5.0):
    """Show evaluation frames without blocking event handling during search."""
    if not math.isfinite(speed) or speed <= 0:
        raise ValueError('speed must be finite and positive')
    if size < 2:
        raise ValueError('size must be at least 2')
    pygame = load_pygame()

    frames = Queue()
    advance = Event()
    stopped = Event()

    def observe(frame):
        if stopped.is_set():
            return False
        advance.clear()
        if stopped.is_set():
            return False
        frames.put(frame)
        advance.wait()
        return not stopped.is_set()

    pygame.display.init()
    pygame.font.init()
    pool = ThreadPoolExecutor(max_workers=1)
    try:
        screen = pygame.display.set_mode((600, 760))
        pygame.display.set_caption(title)
        font = pygame.font.Font(None, 26)
        heading = pygame.font.Font(None, 38)
        clock = pygame.time.Clock()
        future = pool.submit(evaluate_agent, agent_factory, seeds, size=size,
                             observer=observe)
        frame = None
        paths = []
        paused = False
        waiting = False
        shown_at = time.monotonic()
        speed = min(speed, 60.0)
        result = None
        running = True
        while running:
            step = False
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key == pygame.K_SPACE:
                        paused = not paused
                    elif event.key == pygame.K_RIGHT:
                        paused = True
                        step = True
                    elif event.key in (pygame.K_EQUALS, pygame.K_PLUS, pygame.K_UP):
                        speed = min(60.0, speed * 2)
                    elif event.key in (pygame.K_MINUS, pygame.K_DOWN):
                        speed = max(0.25, speed / 2)
            if not running:
                break
            try:
                previous = frame
                frame = frames.get_nowait()
                paths = motion(previous.board, frame.action) if previous and frame.moves else []
                waiting = True
                shown_at = time.monotonic()
            except Empty:
                pass
            if future.done():
                result = future.result()  # Surface agent/checkpoint errors.
            if waiting and (step or (not paused and time.monotonic() - shown_at >= 1 / speed)):
                advance.set()
                waiting = False

            screen.fill('#faf8ef')
            screen.blit(heading.render('2048 / ' + title, True, '#776e65'), (24, 20))
            status = 'Complete - Esc to close' if result is not None else (
                'Paused' if paused else ('Playing' if waiting else 'Thinking...'))
            if frame is not None:
                screen.blit(font.render(
                    f'Game {frame.game}  Seed {frame.seed}  Score {frame.score}  Moves {frame.moves}',
                    True, '#776e65'), (24, 65))
                screen.blit(font.render(
                    f'Max tile {int(frame.board.max())}  Last move: {frame.action or "-"}',
                    True, '#776e65'), (24, 95))
                if frame.finished and result is None:
                    status = 'Game over'
                pygame.draw.rect(screen, '#bbada0', (24, 140, 552, 552), border_radius=12)
                gap = min(10, 100 / size)
                cell = (552 - gap * (size + 1)) / size
                def position(row, col):
                    return pygame.Rect(24 + gap + col * (cell + gap),
                                       140 + gap + row * (cell + gap), cell, cell)

                for row in range(size):
                    for col in range(size):
                        pygame.draw.rect(screen, COLORS[0], position(row, col), border_radius=6)
                duration = min(0.24, 0.9 / speed)
                progress = min(1, (time.monotonic() - shown_at) / duration)
                tile_font = pygame.font.Font(None, max(10, int(cell * 0.46)))
                for row, col, value, scale in tiles(frame.board, paths, progress):
                    rect = position(row, col)
                    center = rect.center
                    rect.size = (int(cell * scale),) * 2
                    rect.center = center
                    if rect.width < 2:
                        continue
                    pygame.draw.rect(screen, COLORS.get(value, '#3c3a32'), rect, border_radius=6)
                    label = tile_font.render(str(value), True,
                                             '#776e65' if value <= 4 else '#f9f6f2')
                    factor = min(scale, rect.width * 0.9 / label.get_width())
                    if factor != 1:
                        label = pygame.transform.smoothscale(label, tuple(
                            max(1, int(d * factor)) for d in label.get_size()))
                    screen.blit(label, label.get_rect(center=center))
            screen.blit(font.render(f'{status}   {speed:g} moves/s', True, '#776e65'), (24, 116))
            screen.blit(font.render('Space: pause   Right: step   +/-: speed   Esc: exit',
                                    True, '#776e65'), (24, 712))
            pygame.display.flip()
            clock.tick(60)
        stopped.set()
        advance.set()
        # A pending search finishes before the worker can observe cancellation.
        return future.result()
    finally:
        stopped.set()
        advance.set()
        pygame.quit()
        pool.shutdown(wait=True)
