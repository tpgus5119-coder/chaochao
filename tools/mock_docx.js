// 모의고사 data/mockR_N.json → 종이 시험지 docx (문제지 + 정답·듣기 대본). 대표님 2026-12-03 "모의고사 6회 시험지 docx로도 만들어줘".
// 쓰기: python3 tools/mock_docx_img.py 6  (webp 그림을 png 로)  →  NODE_PATH=<docx 패키지 폴더> node tools/mock_docx.js 6 <출력 폴더> <png 폴더>
// 듣기는 앱 소리 대신 선생님이 읽도록 대본을 뒤에 싣는다(문항마다 두 번 읽기). 그림은 앱과 같은 파일.
const fs = require('fs'), path = require('path');
const { Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, WidthType, AlignmentType, BorderStyle, ShadingType, PageBreak, HeadingLevel } = require('docx');
const R = path.resolve(__dirname, '..');
const [round, outDir, pngDir] = [process.argv[2] || '6', process.argv[3], process.argv[4]];
const RANGE = { '6': '교재 2권 7·8과' };
const L = 'ABCDEFGHIJ';
const FONT = 'Malgun Gothic';
const W = 9638;   // A4 본문 너비(여백 2cm) DXA
const t = (s, o = {}) => new TextRun({ text: s, font: { ascii: 'Arial', hAnsi: 'Arial', cs: 'Arial', eastAsia: FONT }, size: o.size || 22, bold: o.bold, italics: o.it, color: o.color });
const P = (runs, o = {}) => new Paragraph({ children: Array.isArray(runs) ? runs : [t(runs, o)], spacing: { before: o.before ?? 0, after: o.after ?? 80 }, alignment: o.align, indent: o.indent ? { left: o.indent } : undefined, keepNext: o.keepNext, shading: o.shade ? { type: ShadingType.CLEAR, fill: 'F2F4F7', color: 'auto' } : undefined, border: o.rule ? { bottom: { style: BorderStyle.SINGLE, size: 6, color: '888888', space: 4 } } : undefined });
const img = (f, wpx, hpx) => new ImageRun({ type: 'png', data: fs.readFileSync(path.join(pngDir, f.replace(/\.webp$/, '.png'))), transformation: { width: wpx, height: hpx } });
const line = () => P([t('')], { rule: true, after: 160 });
const none = { top: { style: BorderStyle.NONE, size: 0, color: 'FFFFFF' }, bottom: { style: BorderStyle.NONE, size: 0, color: 'FFFFFF' }, left: { style: BorderStyle.NONE, size: 0, color: 'FFFFFF' }, right: { style: BorderStyle.NONE, size: 0, color: 'FFFFFF' } };
function grid(cells, cols) {   // cells: [[Paragraph...]], 칸 너비 같게
  const cw = Math.floor(W / cols), rows = [];
  for (let i = 0; i < cells.length; i += cols) {
    const r = cells.slice(i, i + cols); while (r.length < cols) r.push([P('')]);
    rows.push(new TableRow({ children: r.map(c => new TableCell({ children: c, width: { size: cw, type: WidthType.DXA }, borders: none, margins: { top: 60, bottom: 60, left: 60, right: 60 } })) }));
  }
  return new Table({ rows, columnWidths: Array(cols).fill(cw), width: { size: cw * cols, type: WidthType.DXA } });
}
function box(paras) {
  const b = { style: BorderStyle.SINGLE, size: 6, color: '7A8599' };
  return new Table({ rows: [new TableRow({ children: [new TableCell({ children: paras, width: { size: W, type: WidthType.DXA }, borders: { top: b, bottom: b, left: b, right: b }, margins: { top: 100, bottom: 100, left: 140, right: 140 } })] })], columnWidths: [W], width: { size: W, type: WidthType.DXA } });
}
const H = (s) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [t(s, { size: 26, bold: true })], spacing: { before: 280, after: 120 }, keepNext: true });
const PTS = { A: '30점', B: '30점', C: '20점' };

function paper(n) {
  const d = JSON.parse(fs.readFileSync(path.join(R, `data/mock${round}_${n}.json`), 'utf8'));
  const secs = []; for (const x of d.q) { const s = secs[secs.length - 1]; if (s && s.name === x.sec) s.q.push(x); else secs.push({ name: x.sec, q: [x] }); }
  const body = [], key = [];
  body.push(P([t(`주간시험 ${round} 모의고사 ${n}`, { size: 36, bold: true })], { after: 60 }));
  body.push(P([t(`${RANGE[round] || ''} · ${d.time}분 · 듣기 30점 · 읽기 30점 · 쓰기 20점`, { size: 20, color: '555555' })], { after: 120 }));
  body.push(P([t('이름: ______________________      점수: ________ / 80', { size: 22 })], { after: 200, rule: true }));
  key.push(new Paragraph({ children: [new PageBreak()] }));
  key.push(P([t(`정답과 듣기 대본 — 모의고사 ${n}`, { size: 32, bold: true })], { after: 60 }));
  key.push(P([t('듣기는 문항마다 두 번 읽어 주세요. 대화는 두 사람이 한 줄씩 읽습니다.', { size: 20, color: '555555' })], { after: 160 }));
  let part = '';
  for (const s of secs) {
    const p0 = s.name[0];
    if (p0 !== part) { part = p0; body.push(P([t(`${{ A: '듣기', B: '읽기', C: '쓰기' }[p0]} (${PTS[p0]})`, { size: 30, bold: true })], { before: 240, after: 60, keepNext: true })); }
    const title = s.name.replace(/^[ABC] [가-힣]+ · /, '');
    body.push(H(title)); key.push(H(s.name.replace(' · ', ' ')));
    const k = s.q[0].k;
    if (s.name.startsWith('A') && k === 'tf') {
      body.push(P('들은 말이 그림과 맞으면 ‘맞다’, 틀리면 ‘틀리다’에 표시하세요.', { size: 20, color: '555555' }));
      body.push(grid(s.q.map((x, i) => [P([t(`${i + 1}.`, { bold: true })]), P([img(x.img, 108, 108)], { align: AlignmentType.CENTER }), P('□ 맞다   □ 틀리다', { size: 18, align: AlignmentType.CENTER })]), 5));
      s.q.forEach((x, i) => key.push(P([t(`${i + 1}. ${x.ans ? '맞다' : '틀리다'}   `, { bold: true }), t(`들은 말: ${x.audio}`, { size: 20 })])));
    } else if (k === 'pick') {
      const opts = s.q[0].opts;
      body.push(P('들은 말에 맞는 그림을 고르세요.', { size: 20, color: '555555' }));
      body.push(grid(opts.map((f, i) => [P([t(L[i], { bold: true })], { align: AlignmentType.CENTER }), P([img(f, 104, 104)], { align: AlignmentType.CENTER })]), 5));
      body.push(P(s.q.map((x, i) => `${i + 1}. ______`).join('      '), { before: 120 }));
      s.q.forEach((x, i) => { const lab = L[opts.indexOf(x.opts[x.ans])]; key.push(P([t(`${i + 1}. ${lab}   `, { bold: true }), t(`들은 말: ${x.audio}`, { size: 20 })])); });
    } else if (k === 'choice' && s.name.startsWith('B 읽기 · 1')) {
      body.push(P('알맞은 말을 골라 빈칸에 쓰세요. (한 번씩만)', { size: 20, color: '555555' }));
      body.push(box([P(s.q[0].opts.join('      '), { align: AlignmentType.CENTER, after: 0, size: 24 })]));
      s.q.forEach((x, i) => body.push(P(`${i + 1}. ${x.prompt}`, { before: 100 })));
      s.q.forEach((x, i) => key.push(P([t(`${i + 1}. ${x.opts[x.ans]}   `, { bold: true }), t(x.exp.split('\n')[1] || '', { size: 20 })])));
    } else if (k === 'choice' && s.q[0].abc) {
      const opts = s.q[0].opts;
      body.push(P('알맞은 대답을 골라 기호를 쓰세요.', { size: 20, color: '555555' }));
      body.push(box(opts.map((o, i) => P(`${L[i]}. ${o}`, { after: 40, size: 21 }))));
      s.q.forEach((x, i) => body.push(P(`${i + 1}. ${x.prompt}   ( ____ )`, { before: 100 })));
      s.q.forEach((x, i) => key.push(P([t(`${i + 1}. ${L[x.ans]}   `, { bold: true }), t(`${opts[x.ans]}`, { size: 20 })])));
    } else if (k === 'choice' || (k === 'tf' && s.name.startsWith('B'))) {
      const listen = s.name.startsWith('A');
      if (listen) body.push(P('듣고 알맞은 답을 고르세요.', { size: 20, color: '555555' }));
      let lastText = null;
      s.q.forEach((x, i) => {
        if (x.text && x.text !== lastText) { body.push(P(x.text, { shade: true, before: 140, after: 80, size: 21 })); lastText = x.text; }
        body.push(P([t(`${i + 1}. `, { bold: true }), t(x.prompt)], { before: 80, keepNext: true }));
        if (k === 'tf') body.push(P('□ 맞다   □ 틀리다', { indent: 360 }));
        else body.push(P(x.opts.map((o, j) => `${L[j]}. ${o}`).join('      '), { indent: 360 }));
        const a = k === 'tf' ? (x.ans ? '맞다' : '틀리다') : `${L[x.ans]}. ${x.opts[x.ans]}`;
        const run = [t(`${i + 1}. ${a}`, { bold: true })];
        if (listen) { key.push(P(run)); String(x.audio).split('\n').forEach((ln, j, arr) => key.push(P(`${arr.length > 1 ? ({ f: '여', m: '남' }[(x.voices || 'fm')[j]] || '') : '들은 말'}: ${ln}`, { indent: 360, size: 20 }))); }
        else key.push(P(run));
      });
    } else if (k === 'type' && s.name.startsWith('A')) {
      body.push(P('듣고 빈칸에 알맞은 말을 쓰세요.', { size: 20, color: '555555' }));
      s.q.forEach((x, i) => body.push(P([t(`${i + 1}. `, { bold: true }), t(x.prompt.replace(/____/g, '__________'))], { before: 100 })));
      s.q.forEach((x, i) => {
        key.push(P([t(`${i + 1}. ${x.acc[0]}`, { bold: true })]));
        String(x.audio).split('\n').forEach((ln, j, arr) => key.push(P(`${arr.length > 1 ? ({ f: '여', m: '남' }[(x.voices || 'fm')[j]] || '') : '들은 말'}: ${ln}`, { indent: 360, size: 20 })));
      });
    } else if (k === 'puzzle') {
      body.push(P('낱말을 바르게 늘어놓아 문장을 쓰세요.', { size: 20, color: '555555' }));
      s.q.forEach((x, i) => { body.push(P([t(`${i + 1}. `, { bold: true }), t(x.tiles.join('  /  '))], { before: 100, keepNext: true })); body.push(line()); });
      s.q.forEach((x, i) => key.push(P([t(`${i + 1}. ${x.vi}`, { bold: true }), t((x.alts && x.alts.length ? `   (또는 ${x.alts.join(' / ')})` : ''), { size: 20 })])));
    } else if (k === 'type') {
      body.push(P('맞는 문장이면 ‘Đúng’에 표시하고, 틀린 문장이면 바르게 고쳐 쓰세요.', { size: 20, color: '555555' }));
      s.q.forEach((x, i) => { body.push(P([t(`${i + 1}. `, { bold: true }), t(x.prompt), t('      □ Đúng', { size: 20 })], { before: 100, keepNext: true })); body.push(line()); });
      s.q.forEach((x, i) => key.push(P([t(`${i + 1}. ${x.prompt === x.fix ? 'Đúng' : x.fix}`, { bold: true }), t(`   ${x.ko || ''}`, { size: 20 })])));
    } else if (k === 'free') {
      const x = s.q[0];
      body.push(P('그림을 보고 문장 5개를 쓰세요.', { size: 20, color: '555555' }));
      body.push(P([img(x.img, 540, 360)], { align: AlignmentType.CENTER }));
      for (let i = 1; i <= (x.n || 5); i++) { body.push(P([t(`${i}.`)], { before: 60, keepNext: true })); body.push(line()); }
      key.push(P('모범 문장 (다른 맞는 문장도 정답)', { size: 20, color: '555555' }));
      x.model.forEach((m, i) => key.push(P([t(`${i + 1}. ${m}`, { bold: true }), t(`   ${(x.model_ko || [])[i] || ''}`, { size: 20 })])));
    } else throw new Error('모르는 문항 꼴 ' + s.name + ' ' + k);
  }
  return new Document({
    styles: { default: { document: { run: { font: { ascii: 'Arial', hAnsi: 'Arial', eastAsia: FONT }, size: 22 } }, heading2: { run: { font: FONT, size: 26, bold: true }, paragraph: { spacing: { before: 280, after: 120 }, keepNext: true } } } },
    sections: [{ properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1134, bottom: 1134, left: 1134, right: 1134 } } }, children: [...body, ...key] }],
  });
}
(async () => {
  fs.mkdirSync(outDir, { recursive: true });
  for (let n = 1; n <= 5; n++) {
    const f = path.join(outDir, `주간시험${round}_모의고사${n}.docx`);
    fs.writeFileSync(f, await Packer.toBuffer(paper(n))); console.log(f);
  }
})();
