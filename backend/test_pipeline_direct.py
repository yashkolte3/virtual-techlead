"""Direct pipeline test — run outside the web server to see errors."""
import asyncio
import logging
import sys
import os

# Ensure we can import app modules
os.environ["DEV_MODE"] = "true"
logging.basicConfig(level=logging.DEBUG, format="%(name)s %(levelname)s: %(message)s", stream=sys.stdout)

async def main():
    # Step 1: test graph builder
    print("=" * 60)
    print("STEP 1: Build analysis graph")
    print("=" * 60)
    try:
        from app.agents.graph_builder import build_analysis_graph
        graph = build_analysis_graph()
        print(f"  OK: graph type = {type(graph).__name__}")
    except Exception as e:
        print(f"  FAIL: {e}")
        import traceback; traceback.print_exc()
        return

    # Step 2: test scanner with the uploaded project files
    print("\n" + "=" * 60)
    print("STEP 2: Test scanner node directly")
    print("=" * 60)
    try:
        from app.agents.nodes.scanner import scanner_node
        from app.config import settings
        from pathlib import Path

        # Find any project directory with source files
        projects_dir = settings.projects_dir
        print(f"  Projects dir: {projects_dir}")
        if not projects_dir.exists():
            print(f"  FAIL: projects dir does not exist")
            return

        project_dirs = list(projects_dir.iterdir())
        print(f"  Found {len(project_dirs)} project directories")
        if not project_dirs:
            print("  FAIL: no project directories found")
            return

        project_dir = project_dirs[0]
        source_dir = project_dir / "source"
        print(f"  Using: {source_dir}")
        print(f"  Source exists: {source_dir.exists()}")

        if source_dir.exists():
            all_files = list(source_dir.rglob("*"))
            print(f"  Source contains {len(all_files)} files/dirs")
            for f in all_files[:10]:
                print(f"    {f}")

        state = {
            "project_id": project_dir.name,
            "project_path": str(source_dir),
            "project_name": "test",
            "current_phase": "preflight",
            "progress_pct": 0.0,
        }
        result = scanner_node(state)
        print(f"  Scanned {result.get('file_count', 0)} files")
        print(f"  File paths: {result.get('file_paths', [])}")
        if result.get("error"):
            print(f"  ERROR: {result['error']}")
            return
    except Exception as e:
        print(f"  FAIL: {e}")
        import traceback; traceback.print_exc()
        return

    # Step 3: Run the full pipeline
    print("\n" + "=" * 60)
    print("STEP 3: Run full pipeline via ainvoke")
    print("=" * 60)
    try:
        final = await graph.ainvoke(state)
        print(f"  Phase: {final.get('current_phase')}")
        print(f"  Error: {final.get('error')}")
        print(f"  File count: {final.get('file_count')}")
        vg = final.get("validated_graph")
        if vg:
            print(f"  Validated graph: {len(vg.get('nodes', []))} nodes, {len(vg.get('edges', []))} edges")
            print(f"  Layers: {len(vg.get('layers', []))}")
            print(f"  Tour steps: {len(vg.get('tour', []))}")
        else:
            print("  No validated graph produced!")
    except Exception as e:
        print(f"  FAIL: {e}")
        import traceback; traceback.print_exc()

asyncio.run(main())
