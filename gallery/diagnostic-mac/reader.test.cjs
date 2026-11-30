'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const os=require('node:os');
const path=require('node:path');
const crypto=require('node:crypto');
const {DatabaseSync}=require('node:sqlite');
const {inspectDatabaseCopy}=require('./reader.cjs');
const {readSnapshot}=require('../integration/snapshot.cjs');

test('real SQLite copy, offline transaction backup, clean source bytes',async()=>{
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'gallery-fixture-'));
  const filename=path.join(dir,'disposable.sqlite');
  const db=new DatabaseSync(filename);
  try {
    db.exec([
      'CREATE TABLE Anime (id TEXT PRIMARY KEY,title TEXT,status TEXT,provider TEXT,description TEXT,image_url TEXT,MalID TEXT,last_updated DATE);',
      'CREATE TABLE MyAnimeList (id TEXT PRIMARY KEY,totalEpisodes INTEGER,watched INTEGER);',
      'CREATE TABLE WatchHistory (id INTEGER PRIMARY KEY,anime_id TEXT,anime_title TEXT,episode_number NUMERIC,current_time REAL,duration REAL,is_completed INTEGER,last_watched TEXT,sub_dub TEXT,hidden INTEGER);',
      "INSERT INTO Anime VALUES ('private-id','Private title','Watching','local','Confidential','https://example.test/cover',NULL,'2026-11-30');",
      "INSERT INTO WatchHistory VALUES (1,'private-id','Private title',2,45,90,0,'2026-11-30','sub',0),(2,'private-id','HIDDEN PRIVATE TITLE',3,20,90,0,'2026-11-30','sub',1);",
    ].join('\n'));
    db.close();
    const before=crypto.createHash('sha256').update(fs.readFileSync(filename)).digest('hex');
    const result=await inspectDatabaseCopy(filename,{readSnapshot});
    assert.deepEqual(result,{
      ok:true,contract:'gallery.snapshot.v1',anime:1,history:1,
      withProgress:1,limit:40,readOnly:true,temporaryCopyDeleted:true,
    });
    const after=crypto.createHash('sha256').update(fs.readFileSync(filename)).digest('hex');
    assert.equal(after,before);
    assert.doesNotMatch(JSON.stringify(result),/Private|private-id|example\.test|HIDDEN|gallery-fixture/);
  } finally {try {db.close();}catch{}fs.rmSync(dir,{recursive:true,force:true});}
});
test('WAL-backed disposable database captured transactionally and untouched',async()=>{
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'gallery-wal-copy-'));
  const file=path.join(dir,'copy.db');
  const db=new DatabaseSync(file);
  try {
    db.exec('PRAGMA journal_mode=WAL');
    db.exec('CREATE TABLE Anime (id TEXT PRIMARY KEY,title TEXT)');
    db.exec("INSERT INTO Anime VALUES ('one','Private')");
    const result=await inspectDatabaseCopy(file,{
      readSnapshot:backupDb=>({
        contract:'gallery.snapshot.v1',
        library:backupDb.prepare('SELECT * FROM Anime').all(),
        watchHistory:[],
      }),
    });
    assert.equal(result.ok,true);
    assert.equal(result.anime,1);
    assert.equal(db.prepare('SELECT COUNT(*) AS n FROM Anime').get().n,1);
  } finally {db.close();fs.rmSync(dir,{recursive:true,force:true});}
});
test('fails closed on inaccessible or invalid file, without disclosing paths',async()=>{
  const p='/private/sensitive/not-a-db.sqlite';
  const result=await inspectDatabaseCopy(p,{readSnapshot});
  assert.equal(result.ok,false);
  assert(!JSON.stringify(result).includes('/private/sensitive'));
  assert.deepEqual(await inspectDatabaseCopy('',{readSnapshot}),{ok:false,code:'NO_FILE'});
});
test('rejects unsupported database schema rather than fabricating records',async()=>{
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'gallery-incompatible-'));
  const p=path.join(dir,'copy.sqlite');
  const db=new DatabaseSync(p);
  try {
    db.exec('CREATE TABLE Movies(id TEXT,title TEXT)');
    db.close();
    const result=await inspectDatabaseCopy(p,{readSnapshot});
    assert.equal(result.ok,false);
  } finally {try {db.close();}catch{}fs.rmSync(dir,{recursive:true,force:true});}
});
test('app is isolated and does not import normal StrawVerse startup or network',()=>{
  const main=fs.readFileSync(path.join(__dirname,'main.cjs'),'utf8');
  const html=fs.readFileSync(path.join(__dirname,'index.html'),'utf8');
  const reader=fs.readFileSync(path.join(__dirname,'reader.cjs'),'utf8');
  const preload=fs.readFileSync(path.join(__dirname,'preload.cjs'),'utf8');
  for(const s of [main,reader,preload])assert.doesNotMatch(s,/require\(['"](?:axios|express|http|https|net|electron-updater|got)['"]\)/);
  assert.doesNotMatch(main,/runStartupCleanup|checkForMappingUpdates|electron\/gui|loadAllScrapers/);
  assert.match(main,/onBeforeRequest/);
  assert.match(main,/contextIsolation:true,nodeIntegration:false/);
  assert.match(main,/sandbox:true/);
  assert.match(reader,/readOnly: true/g);
  assert.match(reader,/await backup\(source, destination\)/);
  assert.match(reader,/fs\.rmSync\(workspace/);
  assert.match(html,/connect-src 'none'/);
  assert.match(html,/img-src 'none'/);
  assert.doesNotMatch(html,/<(?:img|a|form|video|audio)\b/i);
  assert.match(preload,/contextBridge\.exposeInMainWorld/);
  assert.doesNotMatch(preload,/ipcRenderer\.send\(/);
});
