# 노바태스크 안드로이드 앱 (TWA)

https://novatask.co.kr PWA를 Trusted Web Activity로 감싼 구글 플레이용 프로젝트입니다.

- `android/`: Bubblewrap(@bubblewrap/core 1.28) 템플릿으로 만든 Gradle 프로젝트. 패키지명 `kr.co.novatask.app`, targetSdk 36.
- `.github/workflows/android-build.yml`: 서명 안 된 AAB를 빌드해 `build-output/`에 커밋.
- 서명(업로드 키)은 이 저장소 밖에서 합니다. 키 파일은 절대 이 저장소에 올리지 않습니다.
