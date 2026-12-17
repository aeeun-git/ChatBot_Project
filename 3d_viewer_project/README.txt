# 3D GLB 모델 뷰어

## 📦 구조
- public/hello_motion.glb ← 여기에 Blender에서 export한 모델 파일 넣기
- public/viewer.html ← Three.js로 모델 불러오는 페이지
- server.js ← Node.js Express 서버

## ▶ 사용법
1. 필요한 패키지 설치
   ```
   npm install express
   ```

2. 서버 실행
   ```
   node server.js
   ```

3. 브라우저 접속
   ```
   http://localhost:3000
   ```

4. 모델 파일 이름은 반드시 `hello_motion.glb` 여야 합니다.
