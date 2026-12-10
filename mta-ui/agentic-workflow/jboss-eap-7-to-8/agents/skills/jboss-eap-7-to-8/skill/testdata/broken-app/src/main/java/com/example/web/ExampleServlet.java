package com.example.web;

import java.io.IOException;
import javax.servlet.http.HttpServlet;
import javax.servlet.http.HttpServletRequest;
import javax.servlet.http.HttpServletResponse;
import javax.servlet.ServletException;
import org.codehaus.jackson.annotate.JsonProperty;
import com.sun.xml.bind.v2.ContextFactory;
import org.jboss.logging.Cause;
import org.jboss.resteasy.spi.interception.PreProcessInterceptor;

/**
 * Example servlet, see {@link javax.servlet.http.HttpServletRequest}.
 */
public class ExampleServlet extends HttpServlet {

    private static final String CERT_ATTR = "javax.servlet.request.X509Certificate";

    protected void doGet(HttpServletRequest req, HttpServletResponse resp) throws IOException {
        new ResteasyClientBuilder().build();
        resp.getWriter().write("ok");
    }
}
