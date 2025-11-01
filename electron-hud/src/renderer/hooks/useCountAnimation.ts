import { useEffect, useState } from 'react';
import { animate } from 'framer-motion';

/**
 * Animates a number from current to target value
 */
export function useCountAnimation(target: number, duration = 0.5) {
  const [current, setCurrent] = useState(target);

  useEffect(() => {
    const controls = animate(current, target, {
      duration,
      onUpdate(value) {
        setCurrent(Math.round(value));
      },
    });

    return () => controls.stop();
  }, [target]);

  return current;
}
