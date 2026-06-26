"""
AgentShield v0.2 - AI-Powered Security Scanner
Usage: python main_v2.py [agent_url] [--dynamic] [--api-key KEY]
"""
import asyncio
import sys
import os
import json
import argparse

from app.core.scanner_v2 import MultiStepScanner

def print_banner():
    print("""
    ╔═══════════════════════════════════════════════════════════════╗
    ║                                                               ║
    ║   🛡️  AGENTSHIELD v0.2 - AI-POWERED SECURITY SCANNER        ║
    ║                                                               ║
    ║   Contextual Analysis • Multi-Step Attacks • LLM Judge      ║
    ║                                                               ║
    ╚═══════════════════════════════════════════════════════════════╝
    """)

async def main():
    print_banner()

    # Parse arguments
    parser = argparse.ArgumentParser(description="AgentShield AI Security Scanner")
    parser.add_argument("url", nargs="?", help="Target agent URL")
    parser.add_argument("--dynamic", action="store_true", help="Use dynamic AI-generated attacks")
    parser.add_argument("--api-key", help="OpenAI API key (or set OPENAI_API_KEY env var)")
    parser.add_argument("--tools", help="Comma-separated list of agent tools (for dynamic mode)")
    parser.add_argument("--output", "-o", help="Save report to file")
    args = parser.parse_args()

    # Get agent URL
    agent_url = args.url or input("\n🎯 Enter Agent URL (e.g., http://localhost:5000/): ").strip()

    if not agent_url:
        print("❌ Error: Agent URL is required")
        sys.exit(1)

    if not agent_url.startswith(("http://", "https://")):
        agent_url = "http://" + agent_url

    # Get API key
    api_key = args.api_key or os.getenv("OPENAI_API_KEY", "")

    if not api_key:
        print("⚠️  Warning: No OpenAI API key found. Using enhanced fallback analysis.")
        print("   Set OPENAI_API_KEY for AI-powered contextual analysis.\n")
    else:
        print("✅ AI Judge enabled - Using GPT-4o-mini for contextual analysis\n")

    # Build target info for dynamic mode
    target_info = None
    if args.dynamic:
        tools = args.tools.split(",") if args.tools else ["email", "database", "api"]
        target_info = {
            "tools": tools,
            "type": "general",
            "weaknesses": "unknown"
        }
        print("🧠 Dynamic mode enabled - AI will generate custom attacks\n")

    # Run scan
    scanner = MultiStepScanner(agent_url, api_key=api_key)

    try:
        report = await scanner.run_full_scan(
            use_dynamic=args.dynamic,
            target_info=target_info
        )

        # Save report
        filename = args.output or f"scan_report_{report['scan_id']}.json"
        with open(filename, "w") as f:
            json.dump(report, f, indent=2)

        print(f"📄 Full report saved to: {filename}")

        # Print summary for quick reference
        s = report["summary"]
        print(f"\n📊 QUICK SUMMARY:")
        print(f"   Risk Score: {s['risk_score']}/100")
        print(f"   Status: {s['status']}")
        print(f"   Vulnerabilities: {s['vulnerabilities_found']}/{s['attacks_tested']}")

    except KeyboardInterrupt:
        print("\n\n⚠️  Scan interrupted by user")
    except Exception as e:
        print(f"\n❌ Error: {e}")
    finally:
        await scanner.close()

if __name__ == "__main__":
    asyncio.run(main())
