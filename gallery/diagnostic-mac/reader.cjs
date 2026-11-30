'use strict';

// Source is opened read-only. A consistent SQLite backup is made into a
// disposable private temp directory; all SELECTs run against that copy.
// No production startup, maintenance, database migration or network access.
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { DatabaseSync, backup } = require('node:sqlite');

async function inspectDatabaseCopy(sourcePath, {readSnapshot, limit = 40} = {}) {
  if (typeof readSnapshot !== 'function') throw new TypeError('Reader unavailable');
  if (typeof sourcePath !== 'string' || sourcePath.length < 1) return {ok:false, code:'NO_FILE'};
  let workspace;
  let source;
  let copy;
  try {
    const stat = fs.lstatSync(sourcePath);
    if (!stat.isFile() || stat.isSymbolicLink() || stat.size < 100 || stat.size > 1024 * 1024 * 1024 ||
        /-(?:wal|shm|journal)$/i.test(sourcePath)) return {ok:false,code:'INVALID_COPY'};
    // The Finder selection must be a disposable exported copy, never the active
    // application's live database. The source path is not returned or logged.
    workspace = fs.mkdtempSync(path.join(os.tmpdir(), 'gallery-diagnostic-'));
    fs.chmodSync(workspace, 0o700);
    const destination = path.join(workspace, 'snapshot.sqlite');
    source = new DatabaseSync(sourcePath, {
      readOnly: true, timeout: 1000, defensive: true, allowExtension: false,
    });
    // SQLite's backup API captures any WAL pages transactionally, avoiding an
    // inconsistent plain file copy. The only output is private temporary data.
    await backup(source, destination);
    source.close();
    source = null;
    copy = new DatabaseSync(destination, {
      readOnly: true, defensive: true, allowExtension: false,
    });
    // This uses exactly the already-tested Gallery v1 static SELECT contract.
    const snapshot = readSnapshot(copy, {limit});
    if (snapshot?.contract !== 'gallery.snapshot.v1' ||
        !Array.isArray(snapshot.library) || !Array.isArray(snapshot.watchHistory)) {
      return {ok:false, code:'UNSUPPORTED_SCHEMA'};
    }
    const progressRows = snapshot.watchHistory.filter(row =>
      Number.isFinite(row.durationSeconds) && row.durationSeconds > 0 &&
      Number.isFinite(row.currentSeconds)).length;
    // Intentionally no titles, paths, provider addresses, URLs or IDs are
    // exported to the renderer or copied into any diagnostic log/artifact.
    return {
      ok:true, contract:'gallery.snapshot.v1',
      anime: snapshot.library.length, history: snapshot.watchHistory.length,
      withProgress: progressRows,
      limit, readOnly:true, temporaryCopyDeleted:true,
    };
  } catch {
    // SQLite details may include personally identifying local paths.
    return {ok:false,code:'COPY_UNREADABLE_OR_INCOMPATIBLE'};
  } finally {
    try {copy?.close();} catch {}
    try {source?.close();} catch {}
    try {if (workspace) fs.rmSync(workspace,{recursive:true,force:true});} catch {}
  }
}
module.exports = {inspectDatabaseCopy};
