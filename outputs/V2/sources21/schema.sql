CREATE TABLE l1(
  id INT,
  product TEXT,
  created_at TEXT,
  url TEXT,
  title TEXT,
  body TEXT,
  layer,
  yr,
  repo TEXT,
  number INT,
  labels TEXT,
  comments INT,
  reactions INT,
  state TEXT,
  updated_at TEXT,
  disposition,
  label_group TEXT
);
CREATE TABLE l2(
  id INT,
  product TEXT,
  yr,
  label_group TEXT,
  labels TEXT,
  created_at TEXT,
  url TEXT,
  phase TEXT,
  first_legal INT,
  repaired INT,
  legal INT,
  quoted INT,
  relevance,
  feedback,
  needs,
  summary,
  ids,
  proof TEXT,
  quality,
  usage_status
);
CREATE TABLE l3(id INT);
CREATE TABLE accepted(
  tid TEXT,
  id INT,
  sid INT,
  quote TEXT,
  summary TEXT,
  impact TEXT,
  decision TEXT,
  product TEXT,
  created_at TEXT,
  url TEXT,
  title TEXT,
  number INT
);
CREATE TABLE topics(
  tid TEXT,
  name TEXT,
  expression TEXT,
  scope TEXT
);
CREATE TABLE needs(
  tid TEXT,
  name TEXT,
  stage TEXT,
  scene TEXT,
  pain TEXT,
  request TEXT,
  products TEXT,
  frequency INT,
  impact TEXT,
  grade TEXT,
  owner TEXT,
  solution TEXT,
  effort TEXT,
  score REAL,
  priority TEXT,
  status TEXT,
  limits TEXT,
  issue_ids TEXT
);
CREATE TABLE links(
  tid TEXT,
  id INT,
  sid INT,
  quote TEXT,
  summary TEXT,
  impact TEXT,
  decision TEXT
);
CREATE TABLE spans(
  id INT,
  sid INT,
  start INT,
  "end" INT,
  body TEXT
);
CREATE TABLE experimental(
  id INT,
  product TEXT,
  created_at TEXT,
  url TEXT,
  model TEXT,
  version TEXT,
  feedback TEXT,
  needs TEXT,
  summary TEXT,
  quotes TEXT,
  review TEXT,
  status TEXT
);
CREATE TABLE sources(repo text primary key collate nocase, product text, lo text, hi text, checkpoint text, source_type text default 'github');
CREATE TABLE updates(version text primary key, data text);
CREATE TABLE observed(id integer primary key,collected_at text,language text,version text);
CREATE TABLE quarantine(id integer primary key,repo text,updated_at text,reason text);
CREATE VIRTUAL TABLE search using fts5(title,body,content='l1',content_rowid='id',tokenize='unicode61');
CREATE VIEW feedback as select product as product_id, 'github' as source_type,repo as source_id,l1.*,coalesce(collected_at,checkpoint) as collected,
      coalesce(language,'und') as lang, label_group as feedback_type,disposition as quality_status,
      case when disposition='eligible' then 'screened' else 'hold' end privacy_status,
      case when exists(select 1 from accepted a where a.id=l1.id) then 'verified' when exists(select 1 from l2 b where b.id=l1.id) then 'exploratory' else 'unclassified' end evidence_status,
      coalesce(version,'v0') as data_version from l1 join sources using(repo,product) left join observed using(id);
CREATE UNIQUE INDEX feedback_id ON l1(id);
CREATE UNIQUE INDEX feedback_number ON l1(repo,number);
CREATE TABLE notes(id INTEGER PRIMARY KEY,tid TEXT);
