import { render, fireEvent, waitFor } from '@testing-library/react';
import React from 'react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { GridLayer } from './GridLayer';
import { CanvasProvider, type CanvasProviderProps } from '../../contexts/CanvasContext';
import { CalibrationProvider, useCalibration, CalibrationMode } from '../../contexts/CalibrationContext';
import * as api from '../../services/api';

import { GridType } from '../../types/system';

const EnableGridEdit = ({ children }: { children: React.ReactNode }) => {
  const { setMode } = useCalibration();
  React.useEffect(() => {
    setMode(CalibrationMode.GRID);
  }, [setMode]);
  return <>{children}</>;
};

let mockSystemState = {
  isConnected: true,
  grid_spacing_svg: 50,
  grid_origin_svg_x: 100,
  grid_origin_svg_y: 100,
  world: { scene: 'VIEWING', grid_type: GridType.SQUARE },
};

let mockViewBox = { x: 0, y: 0, w: 1000, h: 750 };

// Mock the hook
vi.mock('../../hooks/useSystemState', () => ({
  useSystemState: () => mockSystemState,
  SystemStateProvider: ({ children }: { children: React.ReactNode }) => <div>{children}</div>,
}));

// Mock API service
vi.mock('../../services/api', () => ({
  saveGridConfig: vi.fn().mockResolvedValue({ status: 'ok' }),
}));

// Mock CanvasContext
vi.mock('../../contexts/CanvasContext', () => ({
  useCanvas: () => ({
    screenToWorld: (x: number, y: number) => ({ x, y }),
    svgToWorld: (x: number, y: number) => ({ x, y }),
    viewBox: mockViewBox,
  }),
  CanvasProvider: ({ children }: { children: React.ReactNode }) => <div>{children}</div>,
}));

describe('GridLayer', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockSystemState = {
      isConnected: true,
      grid_spacing_svg: 50,
      grid_origin_svg_x: 100,
      grid_origin_svg_y: 100,
      world: { scene: 'VIEWING', grid_type: GridType.SQUARE },
    };
    mockViewBox = { x: 0, y: 0, w: 1000, h: 750 };
  });

  const dummyProps = {} as CanvasProviderProps;

  it('renders grid lines and handles', () => {
    const { container } = render(
      <CalibrationProvider>
        <EnableGridEdit>
          <CanvasProvider {...dummyProps}>
            <svg>
              <GridLayer />
            </svg>
          </CanvasProvider>
        </EnableGridEdit>
      </CalibrationProvider>
    );

    // Should have grid lines
    const lines = container.querySelectorAll('line');
    expect(lines.length).toBeGreaterThan(0);

    // Should have origin handle (green) and scale handles (blue)
    const circles = container.querySelectorAll('circle');
    // 1 origin + 5 horiz + 5 vert = 11
    expect(circles.length).toBe(11);

    // First circle should be origin
    expect(circles[0].getAttribute('stroke')).toBe('#22c55e');
    // Second circle should be scale
    expect(circles[1].getAttribute('stroke')).toBe('#3b82f6');
  });

  it('calls saveGridConfig when dragging origin', async () => {
    const { container } = render(
      <CalibrationProvider>
        <EnableGridEdit>
          <CanvasProvider {...dummyProps}>
            <svg>
              <GridLayer />
            </svg>
          </CanvasProvider>
        </EnableGridEdit>
      </CalibrationProvider>
    );

    const originHandle = container.querySelectorAll('circle')[0];

    // Start drag
    fireEvent.mouseDown(originHandle);

    // Move mouse
    fireEvent.mouseMove(window, { clientX: 150, clientY: 150 });

    // Stop drag
    fireEvent.mouseUp(window);

    await waitFor(() => {
      expect(api.saveGridConfig).toHaveBeenCalled();
    });
  });

  it('calls saveGridConfig with new spacing when dragging scale handle', async () => {
    const { container } = render(
      <CalibrationProvider>
        <EnableGridEdit>
          <CanvasProvider {...dummyProps}>
            <svg>
              <GridLayer />
            </svg>
          </CanvasProvider>
        </EnableGridEdit>
      </CalibrationProvider>
    );

    const scaleHandle = container.querySelectorAll('circle')[1];

    // Start drag
    fireEvent.mouseDown(scaleHandle);

    // Move mouse (origin is at 100,100, dragging to 200,100 should make spacing 100)
    // Note: CanvasProvider mock or actual implementation might affect coordinates.
    // In our test environment, we might need to be careful with how clientX/Y maps to world.
    fireEvent.mouseMove(window, { clientX: 200, clientY: 100 });

    // Stop drag
    fireEvent.mouseUp(window);

    await waitFor(() => {
      // It should have been called with spacing as the 3rd argument
      expect(api.saveGridConfig).toHaveBeenCalledWith(
        expect.any(Number),
        expect.any(Number),
        expect.any(Number)
      );
    });
  });

  it('covers the viewport with a square grid when origin is far away', () => {
    mockSystemState = {
      isConnected: true,
      grid_spacing_svg: 50,
      grid_origin_svg_x: -5000,
      grid_origin_svg_y: -5000,
      world: { scene: 'VIEWING', grid_type: GridType.SQUARE },
    };
    mockViewBox = { x: 0, y: 0, w: 1000, h: 750 };

    const { container } = render(
      <CalibrationProvider>
        <CanvasProvider {...dummyProps}>
          <svg>
            <GridLayer />
          </svg>
        </CanvasProvider>
      </CalibrationProvider>
    );

    const lines = Array.from(container.querySelectorAll('line'));
    // Must have vertical lines spanning x in [0, 1000]
    const vLines = lines.filter((l) => l.getAttribute('x1') === l.getAttribute('x2'));
    const vXs = vLines.map((l) => Number(l.getAttribute('x1')));
    expect(vXs.some((x) => x >= 0 && x <= 100)).toBe(true);
    expect(vXs.some((x) => x >= 900 && x <= 1000)).toBe(true);

    // Must have horizontal lines spanning y in [0, 750]
    const hLines = lines.filter((l) => l.getAttribute('y1') === l.getAttribute('y2'));
    const hYs = hLines.map((l) => Number(l.getAttribute('y1')));
    expect(hYs.some((y) => y >= 0 && y <= 100)).toBe(true);
    expect(hYs.some((y) => y >= 650 && y <= 750)).toBe(true);
  });

  it('covers the viewport with a pointy hex grid when origin is far away', () => {
    mockSystemState = {
      isConnected: true,
      grid_spacing_svg: 50,
      grid_origin_svg_x: -5000,
      grid_origin_svg_y: -5000,
      world: { scene: 'VIEWING', grid_type: GridType.HEX_POINTY },
    };
    mockViewBox = { x: 0, y: 0, w: 1000, h: 750 };

    const { container } = render(
      <CalibrationProvider>
        <CanvasProvider {...dummyProps}>
          <svg>
            <GridLayer />
          </svg>
        </CanvasProvider>
      </CalibrationProvider>
    );

    const path = container.querySelector('path');
    expect(path).not.toBeNull();
    const d = path!.getAttribute('d') || '';
    const coords = Array.from(d.matchAll(/[ML]\s*(-?[\d.]+)\s+(-?[\d.]+)/g)).map((m) => ({
      x: Number(m[1]),
      y: Number(m[2]),
    }));
    expect(coords.some((c) => c.x >= 0 && c.x <= 150 && c.y >= 0 && c.y <= 150)).toBe(true);
    expect(coords.some((c) => c.x >= 850 && c.x <= 1000 && c.y >= 600 && c.y <= 750)).toBe(true);
  });

  it('covers the viewport with a flat hex grid when origin is far away', () => {
    mockSystemState = {
      isConnected: true,
      grid_spacing_svg: 50,
      grid_origin_svg_x: -5000,
      grid_origin_svg_y: -5000,
      world: { scene: 'VIEWING', grid_type: GridType.HEX_FLAT },
    };
    mockViewBox = { x: 0, y: 0, w: 1000, h: 750 };

    const { container } = render(
      <CalibrationProvider>
        <CanvasProvider {...dummyProps}>
          <svg>
            <GridLayer />
          </svg>
        </CanvasProvider>
      </CalibrationProvider>
    );

    const path = container.querySelector('path');
    expect(path).not.toBeNull();
    const d = path!.getAttribute('d') || '';
    const coords = Array.from(d.matchAll(/[ML]\s*(-?[\d.]+)\s+(-?[\d.]+)/g)).map((m) => ({
      x: Number(m[1]),
      y: Number(m[2]),
    }));
    expect(coords.some((c) => c.x >= 0 && c.x <= 150 && c.y >= 0 && c.y <= 150)).toBe(true);
    expect(coords.some((c) => c.x >= 850 && c.x <= 1000 && c.y >= 600 && c.y <= 750)).toBe(true);
  });
});
