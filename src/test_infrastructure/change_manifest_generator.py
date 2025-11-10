"""
Change Manifest Generator

Generates change_manifest.json documenting all code changes made.

Tracks:
- New files created
- Modified files
- File sizes and line counts
- FIX-IDs and timestamps

FIX-ID: FIX-20251101-change-manifest-generator
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
import hashlib


class ChangeManifestGenerator:
    """
    Generate change manifest documenting all code changes.

    Output: artifacts/change_manifest.json
    """

    def __init__(self, project_root: Optional[Path] = None):
        """
        Initialize change manifest generator.

        Args:
            project_root: Project root directory
        """
        self.project_root = project_root or Path(__file__).parent.parent.parent
        self.artifacts_dir = self.project_root / 'artifacts'

    def generate_manifest(self) -> Dict:
        """
        Generate change manifest by scanning project files.

        Returns:
            Manifest dict with file changes
        """
        print("=" * 60)
        print("CHANGE MANIFEST GENERATOR")
        print("=" * 60)
        print(f"Project root: {self.project_root}")
        print()

        # Files created/modified for AI drafting implementation
        tracked_files = [
            # Phase 1: Foundation
            'src/core/email_draft_bundle.py',
            'src/mcps/__init__.py',
            'src/mcps/mcp_logger.py',
            'src/mcps/gmail_mcp_wrapper.py',
            'src/mcps/gcal_mcp_wrapper.py',

            # Phase 2: Core Engine
            'src/core/intent_detector.py',
            'src/core/thread_context_extractor.py',
            'src/core/meeting_proposal_engine.py',
            'src/core/production_draft_generator.py',

            # Phase 3: Test Infrastructure
            'src/test_infrastructure/__init__.py',
            'src/test_infrastructure/shadow_mailbox_generator.py',
            'src/test_infrastructure/g1_test_harness.py',
            'src/test_infrastructure/g3_test_harness.py',
            'src/test_infrastructure/change_manifest_generator.py',

            # Test files
            'test_mcp_wrappers.py',
            'test_intent_detector.py',
            'test_production_draft_generator.py',
            'generate_shadow_mailbox.py',

            # Artifacts (if present)
            'artifacts/MCP_receipts.json',
            'artifacts/shadow_mailbox.json',
            'artifacts/G1_test_report.json',
            'artifacts/G3_test_report.json',
        ]

        # Scan tracked files
        file_changes = []

        for file_path in tracked_files:
            full_path = self.project_root / file_path

            if full_path.exists():
                file_info = self._analyze_file(full_path, file_path)
                file_changes.append(file_info)
            else:
                # File not yet created (e.g., artifacts not generated)
                pass

        # Build manifest
        manifest = {
            'generated_at': datetime.utcnow().isoformat() + 'Z',
            'project_root': str(self.project_root),
            'total_files': len(file_changes),
            'total_lines': sum(f['line_count'] for f in file_changes if f.get('line_count')),
            'files': file_changes,
            'metadata': {
                'implementation': 'AI Drafting - Phase 1-3',
                'fix_id_prefix': 'FIX-20251101',
                'tracking_method': 'manual_file_list'
            }
        }

        # Save manifest
        self._save_manifest(manifest)

        # Print summary
        self._print_summary(manifest)

        return manifest

    def _analyze_file(self, full_path: Path, relative_path: str) -> Dict:
        """Analyze single file and extract metadata."""
        stats = full_path.stat()

        # Count lines
        try:
            with open(full_path, 'r') as f:
                lines = f.readlines()
                line_count = len(lines)

            # Extract FIX-ID if present
            fix_id = None
            for line in lines[:20]:  # Check first 20 lines
                if 'FIX-ID:' in line:
                    fix_id = line.split('FIX-ID:')[1].strip()
                    break

        except Exception:
            line_count = 0
            fix_id = None

        # Calculate file hash
        try:
            with open(full_path, 'rb') as f:
                file_hash = hashlib.md5(f.read()).hexdigest()
        except Exception:
            file_hash = None

        return {
            'path': relative_path,
            'size_bytes': stats.st_size,
            'line_count': line_count,
            'modified_time': datetime.fromtimestamp(stats.st_mtime).isoformat(),
            'fix_id': fix_id,
            'file_hash': file_hash,
            'status': 'created'  # Assume all tracked files are new creations
        }

    def _save_manifest(self, manifest: Dict):
        """Save manifest to artifacts/change_manifest.json."""
        output_path = self.artifacts_dir / 'change_manifest.json'
        self.artifacts_dir.mkdir(parents=True, exist_ok=True)

        with open(output_path, 'w') as f:
            json.dump(manifest, f, indent=2)

        print(f"\n✓ Change manifest saved: {output_path}")

    def _print_summary(self, manifest: Dict):
        """Print manifest summary."""
        print("\nCHANGE MANIFEST SUMMARY")
        print("=" * 60)
        print(f"Total files: {manifest['total_files']}")
        print(f"Total lines: {manifest['total_lines']}")
        print()
        print("Files by phase:")

        # Group by phase
        phases = {
            'Phase 1 (Foundation)': [],
            'Phase 2 (Core Engine)': [],
            'Phase 3 (Test Infrastructure)': [],
            'Tests': [],
            'Artifacts': []
        }

        for file_info in manifest['files']:
            path = file_info['path']

            if path.startswith('src/core/email_draft_bundle') or path.startswith('src/mcps/'):
                phases['Phase 1 (Foundation)'].append(path)
            elif path.startswith('src/core/') and 'email_draft_bundle' not in path:
                phases['Phase 2 (Core Engine)'].append(path)
            elif path.startswith('src/test_infrastructure/'):
                phases['Phase 3 (Test Infrastructure)'].append(path)
            elif path.startswith('test_') or path.startswith('generate_'):
                phases['Tests'].append(path)
            elif path.startswith('artifacts/'):
                phases['Artifacts'].append(path)

        for phase, files in phases.items():
            if files:
                print(f"\n{phase}: {len(files)} files")
                for f in files:
                    print(f"  - {f}")


if __name__ == '__main__':
    generator = ChangeManifestGenerator()
    manifest = generator.generate_manifest()
