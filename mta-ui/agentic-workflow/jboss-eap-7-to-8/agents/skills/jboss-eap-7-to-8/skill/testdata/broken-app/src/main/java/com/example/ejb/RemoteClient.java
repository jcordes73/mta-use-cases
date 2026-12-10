package com.example.ejb;

import javax.naming.InitialContext;
import org.hornetq.api.core.client.ClientSessionFactory;
import org.picketbox.datasource.security.SecureIdentityLoginModule;

public class RemoteClient {
    public Object lookup() throws Exception {
        return new InitialContext("remote://localhost:4447");
    }
}
