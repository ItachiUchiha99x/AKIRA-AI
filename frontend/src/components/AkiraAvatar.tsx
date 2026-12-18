import { useRef, useMemo } from 'react';
import { Canvas, useFrame } from '@react-three/fiber';
import { OrbitControls } from '@react-three/drei';
import * as THREE from 'three';
import type { AvatarState } from '../types';

interface AvatarProps {
  state: AvatarState;
  speakingLevel: number;
  highQuality: boolean;
  accentColor: string;
  autoBlink: boolean;
}

const STATE_COLORS: Record<AvatarState, string> = {
  neutral: '#38bdf8',
  listening: '#22d3ee',
  thinking: '#a78bfa',
  speaking: '#10b981',
  happy: '#f59e0b',
  analytical: '#60a5fa'
};

function AkiraHeadMesh({ state, speakingLevel, highQuality, accentColor, autoBlink }: AvatarProps) {
  const groupRef = useRef<THREE.Group>(null);
  const leftEyeRef = useRef<THREE.Mesh>(null);
  const rightEyeRef = useRef<THREE.Mesh>(null);
  const mouthRef = useRef<THREE.Mesh>(null);
  const ringRef = useRef<THREE.Mesh>(null);
  const blinkTimer = useRef(0);

  const particlesGeo = useMemo(() => {
    const count = highQuality ? 420 : 120;
    const pos = new Float32Array(count * 3);
    for (let i = 0; i < count; i++) {
      const r = 1.9 + Math.random() * 1.4;
      const theta = Math.random() * Math.PI * 2;
      const phi = Math.acos(2 * Math.random() - 1);
      pos[i * 3] = r * Math.sin(phi) * Math.cos(theta);
      pos[i * 3 + 1] = r * Math.cos(phi);
      pos[i * 3 + 2] = r * Math.sin(phi) * Math.sin(theta);
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    return geo;
  }, [highQuality]);

  useFrame(({ clock, pointer }, delta) => {
    const t = clock.getElapsedTime();
    if (groupRef.current) {
      groupRef.current.position.y = Math.sin(t * 1.4) * 0.08;
      groupRef.current.rotation.y = THREE.MathUtils.lerp(groupRef.current.rotation.y, pointer.x * 0.35, 0.06);
      groupRef.current.rotation.x = THREE.MathUtils.lerp(groupRef.current.rotation.x, -pointer.y * 0.2, 0.06);
    }
    if (ringRef.current) {
      ringRef.current.rotation.z = t * (state === 'thinking' ? 1.4 : 0.35);
      ringRef.current.rotation.x = Math.PI / 2.2 + Math.sin(t * 0.8) * 0.08;
    }
    if (autoBlink && leftEyeRef.current && rightEyeRef.current) {
      blinkTimer.current += delta;
      const isBlink = (blinkTimer.current % 3.8) > 3.66;
      const sy = isBlink ? 0.12 : state === 'happy' ? 0.65 : 1.0;
      leftEyeRef.current.scale.y = THREE.MathUtils.lerp(leftEyeRef.current.scale.y, sy, 0.35);
      rightEyeRef.current.scale.y = THREE.MathUtils.lerp(rightEyeRef.current.scale.y, sy, 0.35);
    }
    if (mouthRef.current) {
      const targetScaleY = state === 'speaking' ? 0.35 + Math.abs(Math.sin(t * 14)) * 1.15 + speakingLevel * 0.8 : 0.22;
      mouthRef.current.scale.y = THREE.MathUtils.lerp(mouthRef.current.scale.y, targetScaleY, 0.3);
    }
  });

  const activeHex = accentColor || STATE_COLORS[state];

  return (
    <>
      <group ref={groupRef}>
        <mesh>
          <sphereGeometry args={[0.92, highQuality ? 48 : 24, highQuality ? 48 : 24]} />
          <meshStandardMaterial color="#0f172a" metalness={0.78} roughness={0.2} />
        </mesh>
        <mesh scale={[1.015, 1.015, 1.015]}>
          <icosahedronGeometry args={[0.92, highQuality ? 2 : 1]} />
          <meshBasicMaterial color={activeHex} wireframe transparent opacity={0.18} />
        </mesh>
        <mesh ref={leftEyeRef} position={[-0.31, 0.18, 0.84]}>
          <capsuleGeometry args={[0.07, 0.14, 6, 12]} />
          <meshBasicMaterial color={activeHex} />
        </mesh>
        <mesh ref={rightEyeRef} position={[0.31, 0.18, 0.84]}>
          <capsuleGeometry args={[0.07, 0.14, 6, 12]} />
          <meshBasicMaterial color={activeHex} />
        </mesh>
        <mesh ref={mouthRef} position={[0, -0.27, 0.85]}>
          <boxGeometry args={[0.38, 0.08, 0.06]} />
          <meshBasicMaterial color={activeHex} />
        </mesh>
        <mesh ref={ringRef} rotation={[Math.PI / 2.2, 0, 0]}>
          <torusGeometry args={[1.42, 0.02, 16, highQuality ? 96 : 48]} />
          <meshBasicMaterial color={activeHex} transparent opacity={0.65} />
        </mesh>
      </group>
      <points geometry={particlesGeo}>
        <pointsMaterial size={0.03} color={activeHex} transparent opacity={0.6} />
      </points>
    </>
  );
}

export function AkiraAvatar(props: AvatarProps) {
  return (
    <Canvas camera={{ position: [0, 0.2, 3.8], fov: 42 }} dpr={props.highQuality ? [1, 2] : [1, 1]}>
      <ambientLight intensity={0.45} />
      <pointLight position={[3, 3, 4]} intensity={1.8} color="#38bdf8" />
      <pointLight position={[-3, -2, 2]} intensity={0.9} color="#818cf8" />
      <AkiraHeadMesh {...props} />
      <OrbitControls enablePan={false} minDistance={2.4} maxDistance={6.2} />
    </Canvas>
  );
}
