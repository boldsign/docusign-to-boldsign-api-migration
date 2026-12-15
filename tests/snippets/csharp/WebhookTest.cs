// Runs the webhooks.md C# handler (WebhookController.BoldSignWebhook) against signed requests,
// the same cases as the Node.js test: HMAC-SHA256(secret, t + "." + body), 300 s tolerance.
using System;
using System.Collections.Generic;
using System.IO;
using System.Security.Cryptography;
using System.Text;
using System.Threading.Tasks;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Microsoft.AspNetCore.Mvc.Infrastructure;
using Microsoft.Extensions.Configuration;

public static class WebhookTest
{
    const string Secret = "whsec_test_secret";
    const string Body = "{\"event\":{\"eventType\":\"Completed\"},\"data\":{\"documentId\":\"doc-1\"}}";

    static string Sign(string secret, string payload) =>
        Convert.ToHexString(new HMACSHA256(Encoding.UTF8.GetBytes(secret)).ComputeHash(Encoding.UTF8.GetBytes(payload))).ToLowerInvariant();

    static async Task<int> Send(string header)
    {
        var config = new ConfigurationBuilder()
            .AddInMemoryCollection(new Dictionary<string, string> { ["BoldSign:WebhookSecret"] = Secret }).Build();
        var ctx = new DefaultHttpContext();
        ctx.Request.Body = new MemoryStream(Encoding.UTF8.GetBytes(Body));
        if (header != null) ctx.Request.Headers["X-BoldSign-Signature"] = header;
        var controller = new WebhookController(config) { ControllerContext = new ControllerContext { HttpContext = ctx } };
        var result = await controller.BoldSignWebhook();
        return result is IStatusCodeActionResult s ? s.StatusCode ?? 0 : 0;
    }

    public static async Task<int> Run()
    {
        long now = DateTimeOffset.UtcNow.ToUnixTimeSeconds(), old = now - 600;
        var cases = new (string name, string header, int expected)[]
        {
            ("valid signature", $"t={now}, s0={Sign(Secret, $"{now}.{Body}")}", 200),
            ("valid signature in s1 (secret rotation)", $"t={now}, s0={Sign("old", $"{now}.{Body}")}, s1={Sign(Secret, $"{now}.{Body}")}", 200),
            ("wrong secret", $"t={now}, s0={Sign("wrong", $"{now}.{Body}")}", 401),
            ("body HMAC without timestamp", $"t={now}, s0={Sign(Secret, Body)}", 401),
            ("signature older than 300 s", $"t={old}, s0={Sign(Secret, $"{old}.{Body}")}", 401),
            ("missing header", null, 401),
        };
        int fails = 0;
        foreach (var c in cases)
        {
            int got;
            try { got = await Send(c.header); } catch (Exception e) { got = -1; Console.WriteLine($"     {e.GetType().Name}: {e.Message}"); }
            bool ok = got == c.expected;
            if (!ok) fails++;
            Console.WriteLine($"{(ok ? "ok  " : "FAIL")} {c.name}: {got} (expected {c.expected})");
        }
        return fails;
    }
}

public partial class Check
{
    public static async Task<int> Main() => await WebhookTest.Run() == 0 ? 0 : 1;
}
