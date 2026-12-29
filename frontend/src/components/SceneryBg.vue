<template>
  <div class="scenery" aria-hidden="true">
    <svg viewBox="0 0 1600 900" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <linearGradient id="sc-sky" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stop-color="#fdf7e6" />
          <stop offset="0.45" stop-color="#e9f3e8" />
          <stop offset="1" stop-color="#c4e2d6" />
        </linearGradient>
        <radialGradient id="sc-halo" cx="0.5" cy="0.5" r="0.5">
          <stop offset="0" stop-color="#ffe2a1" stop-opacity="0.9" />
          <stop offset="0.55" stop-color="#ffe2a1" stop-opacity="0.32" />
          <stop offset="1" stop-color="#ffe2a1" stop-opacity="0" />
        </radialGradient>
        <linearGradient id="sc-sun" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stop-color="#ffe9b8" />
          <stop offset="1" stop-color="#f0a548" />
        </linearGradient>
        <linearGradient id="sc-m1" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stop-color="#cfe6da" />
          <stop offset="1" stop-color="#a9d3c0" />
        </linearGradient>
        <linearGradient id="sc-m2" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stop-color="#9fd0b9" />
          <stop offset="1" stop-color="#6cb296" />
        </linearGradient>
        <linearGradient id="sc-m3" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stop-color="#62a98e" />
          <stop offset="1" stop-color="#35856b" />
        </linearGradient>
        <linearGradient id="sc-hill" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stop-color="#2f8067" />
          <stop offset="1" stop-color="#1c6652" />
        </linearGradient>
        <linearGradient id="sc-fore" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stop-color="#17594a" />
          <stop offset="1" stop-color="#0e3f34" />
        </linearGradient>
      </defs>

      <!-- 天空 -->
      <rect width="1600" height="900" fill="url(#sc-sky)" />

      <!-- 朝阳 -->
      <circle cx="1130" cy="318" r="280" fill="url(#sc-halo)" />
      <circle cx="1130" cy="318" r="112" fill="url(#sc-sun)" />
      <circle cx="1130" cy="318" r="112" fill="none" stroke="#fff3d4" stroke-opacity="0.55" stroke-width="2" />

      <!-- 飞鸟 -->
      <g fill="none" stroke="#2a6b58" stroke-linecap="round" stroke-width="3" opacity="0.5">
        <path d="M512 300 q 11 -12 22 0 q 11 -12 22 0" />
        <path d="M598 250 q 8 -9 16 0 q 8 -9 16 0" />
        <path d="M680 318 q 7 -8 14 0 q 7 -8 14 0" />
      </g>

      <!-- 远山 -->
      <path d="M0,540 C 180,450 320,480 480,420 S 800,330 960,430 S 1320,380 1600,470 L1600,900 L0,900 Z" fill="url(#sc-m1)" opacity="0.92" />
      <path d="M0,600 C 180,520 300,560 460,500 S 760,470 920,540 S 1280,480 1600,560 L1600,900 L0,900 Z" fill="url(#sc-m2)" opacity="0.9" />
      <!-- 山间薄雾 -->
      <ellipse cx="620" cy="560" rx="520" ry="34" fill="#ffffff" opacity="0.22" />
      <ellipse cx="1240" cy="590" rx="420" ry="28" fill="#ffffff" opacity="0.18" />

      <!-- 中层青山 -->
      <path d="M0,690 C 220,608 360,648 560,596 S 900,606 1080,656 S 1400,604 1600,644 L1600,900 L0,900 Z" fill="url(#sc-m3)" />

      <!-- 近处丘陵 -->
      <path d="M0,764 C 240,694 420,724 640,704 S 1020,742 1240,712 S 1480,692 1600,722 L1600,900 L0,900 Z" fill="url(#sc-hill)" />

      <!-- 前景田垄 -->
      <path d="M0,838 C 260,780 520,800 760,810 S 1200,790 1600,820 L1600,900 L0,900 Z" fill="url(#sc-fore)" />
      <g fill="none" stroke="#f2c879" stroke-linecap="round">
        <path d="M0,862 C 260,804 520,824 760,834 S 1200,814 1600,844" stroke-width="2.4" opacity="0.5" />
        <path d="M0,880 C 280,822 540,842 780,852 S 1220,832 1600,862" stroke-width="1.8" opacity="0.34" />
        <path d="M0,896 C 300,840 560,860 800,870 S 1240,850 1600,880" stroke-width="1.4" opacity="0.22" />
      </g>
    </svg>
  </div>
</template>

<style scoped>
.scenery {
  position: absolute;
  inset: 0;
  overflow: hidden;
  pointer-events: none;
}

.scenery svg {
  display: block;
  width: 100%;
  height: 100%;
}
</style>
