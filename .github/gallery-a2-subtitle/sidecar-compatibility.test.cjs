'use strict';
/* Standalone compatibility proofs ONLY. This does not grant A2 file access. */
const test=require('node:test');
const assert=require('node:assert/strict');
const {toWebVtt,timestamp}=require('../../gallery/app/subtitles.js');

test('converts real SRT cue numbers, Windows CRLF, BOM and UTF-8 anime dialogue',()=>{
 const s='\uFEFF1\r\n00:00:00,100 --> 00:00:01,600\r\nこんにちは世界 🌸\r\n第二行: ÆØÅ é\r\n\r\n2\r\n00:00:01,650 --> 00:00:01,950\r\n次の字幕\r\n';
 const v=toWebVtt(s);
 assert.match(v,/^WEBVTT\n\n00:00:00\.100 --> 00:00:01\.600\nこんにちは世界 🌸\n第二行: ÆØÅ é/);
 assert.match(v,/00:00:01\.650 --> 00:00:01\.950\n次の字幕/);
 assert.equal((v.match(/ --> /g)||[]).length,2);
});
test('retains clean WebVTT content, UTF-8, cue identifiers and styling without destroying it',()=>{
 const original='WEBVTT\n\nname-1\n00:00:00.250 --> 00:00:01.400\nHej æøå <i>ven</i>\n';
 assert.equal(toWebVtt(original),original);
});
test('converts SubRip timing with optional hours and fractional hundredths',()=>{
 const v=toWebVtt('00:00,1 --> 00:01,25\nStart\n\n1:02:03,4 --> 1:02:04,56\nLong episode');
 assert.match(v,/00:00:00\.100 --> 00:00:01\.250/);
 assert.match(v,/01:02:03\.400 --> 01:02:04\.560/);
});
test('skips invalid SRT cue blocks while preserving separately valid blocks',()=>{
 const v=toWebVtt('1\n00:00:01,000 --> 00:00:00,000\nBad order\n\n2\n00:00:00,100 --> 00:00:01,000\nGood');
 assert.equal((v.match(/ --> /g)||[]).length,1);
 assert.match(v,/Good/);
 assert.doesNotMatch(v,/Bad order/);
});
test('rejects plain text, ASS/SSA and non-text input rather than reporting support',()=>{
 for(const data of ['hello','', '[Script Info]\nTitle: Example\n[V4+ Styles]','Dialogue: 0,0:00:00.00,0:00:01.00',null,42]){
  assert.throws(()=>toWebVtt(data), /Subtitle content must be text|No usable subtitle cues/);
 }
});
test('rejects unusable timestamps and blank subtitle messages',()=>{
 for(const s of ['1\n00:00:00,500 --> 00:00:00,400\nBackwards',
  '1\n00:61:00,000 --> 00:62:00,000\nBad minutes',
  '1\n00:00:00,000 --> 00:00:01,000\n   ',
  '1\n00:00:01,000 --> 00:00:01,000\nZero duration']){
  assert.throws(()=>toWebVtt(s),/No usable subtitle cues/);
 }
});
test('time formatting keeps hours, minutes, seconds and milliseconds',()=>{
 assert.equal(timestamp(3723.045),'01:02:03.045');
 assert.equal(timestamp(0),'00:00:00.000');
});
