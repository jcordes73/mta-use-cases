package com.example;

import javax.naming.InitialContext;
import javax.sql.DataSource;
import javax.crypto.Cipher;
import javax.annotation.processing.Processor;
import javax.transaction.xa.XAResource;
import javax.xml.parsers.DocumentBuilder;

public class LegacyUtil {
    DataSource ds;
    javax.sql.DataSource lookup() throws Exception { return ds; }
}
