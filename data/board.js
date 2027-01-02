// 리뷰 게시판의 글과 자료실 목록. 승인받은 글만 넣는다.
// posts: { id(영문·숫자·-), group(review|analysis|summary), date, title, summary, body[문단], sources[{n,u}] }
// files: { kind, title, text, meta, button } 실제 파일은 이 공개 저장소에 올리지 않는다.
window.__BOARD__ = { posts: [], files: [], notice: "" };
