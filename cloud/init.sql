CREATE TABLE ic_quota(id INT PRIMARY KEY,ledger JSON NOT NULL) ENGINE=InnoDB;
INSERT INTO ic_quota VALUES(1,JSON_OBJECT('date','','total',0,'spent',0,'hits',JSON_OBJECT(),'busy',JSON_OBJECT()));
