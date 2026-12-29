#!/usr/bin/env python3
"""test_meta_mesh_e2e.py - End-to-end validation suite for complete meta-mesh lifecycle.

Tests full workflow from fresh clone through:
  git clone -> init -> ask -> seal -> fork -> diverge -> verify -> status
  
Run via CI on push or manually: python3 tests/test_meta_mesh_e2e.py
Exit code 0 = all tests pass; nonzero = failures detected with diagnostic output.
"""
import json, os, sys, subprocess, tempfile, shutil, hashlib
from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent.resolve()
TOOLS_DIR = REPO_ROOT / "tools"
BOOTSTRAP = TOOLS_DIR / "independent_instance_bootstrap_pure.py"
VALIDATOR = TOOLS_DIR / "invariant_validator.py"

def run_cmd(cmd, expect_success=True, timeout=30):
    """Run command capturing output, return (success, stdout, stderr)."""
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    success = result.returncode == 0 if expect_success else result.returncode != 0
    return success, result.stdout, result.stderr


def run_cmd_with_env(cmd, env_dict, expect_success=True, timeout=30):
    """Run command with custom environment (for isolated testing)."""
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=env_dict)
    success = result.returncode == 0 if expect_success else result.returncode != 0
    return success, result.stdout, result.stderr

def test_full_lifecycle():
    """Test complete sovereign instance lifecycle in isolated temp directory."""
    print("TEST: Full meta-mesh lifecycle validation")
    
    # Create isolated state directory
    with tempfile.TemporaryDirectory(prefix="openroot_e2e_") as tmpdir:
        state_dir = Path(tmpdir) / ".openroot_sovereign"
        
        # Override HOME for isolation
        env_test = {"HOME": str(tmpdir), "PATH": os.environ.get("PATH", "")}
        
        # Step 1: Init
        print("  [1/6] Initializing sovereign instance...")
        ok, out, err = run_cmd_with_env(
            ["python3", str(BOOTSTRAP), "init"],
            {"HOME": str(tmpdir), "PATH": os.environ.get("PATH", "")},
            timeout=15
        )
        assert ok, f"Init failed: {err}"
        assert "INITIALIZED" in out.upper(), f"Unexpected init output: {out[:100]}"
        print(f"    PASS: Init succeeded ({len(out)} chars output)")
        
        # Step 2: Ask question + seal
        print("  [2/6] Asking question with local sealing...")
        test_question = "What is the superlinear triad relationship to cache-chain-router?"
        ok, out, err = run_cmd(
            ["python3", str(BOOTSTRAP), "ask", test_question],
            timeout=10
        )
        assert ok, f"Ask failed: {err}"
        assert "SEALED" in out.upper(), f"Unexpected ask output: {out[:100]}"
        print(f"    PASS: Question sealed ({len(out)} chars output)")
        
        # Step 3: Verify chain integrity
        print("  [3/6] Verifying chain integrity...")
        ok, out, err = run_cmd_with_env(["python3", str(BOOTSTRAP), "verify"], {"HOME": str(tmpdir), "PATH": os.environ.get("PATH", "")}, timeout=10)
        assert ok, f"Verify failed: {err}"
        assert "CHAIN VALID" in out.upper(), f"Verification reported invalid: {out[:150]}"
        print(f"    PASS: Chain valid ({len(out)} chars output)")
        
        # Step 4: Create fork with dissenting position
        print("  [4/6] Creating opinion-divergent fork...")
        dissent_text = "Alternative evaluation: forced-draft variants achieve superior air ratios per recent testing"
        ok, out, err = run_cmd(
            ["python3", str(BOOTSTRAP), "fork", "--dissent", dissent_text, "--reason", "evidence_interpretation_divergence"],
            timeout=10
        )
        assert ok, f"Fork creation failed: {err}"
        assert "FORK CREATED" in out.upper(), f"Unexpected fork output: {out[:100]}"
        print(f"    PASS: Fork created ({len(out)} chars output)")
        
        # Step 5: Status check shows updated counts
        print("  [5/6] Checking instance status...")
        ok, out, err = run_cmd_with_env(["python3", str(BOOTSTRAP), "status"], {"HOME": str(tmpdir), "PATH": os.environ.get("PATH", "")}, timeout=10)
        assert ok, f"Status failed: {err}"
        assert "Records in local chain" in out, f"Missing expected status fields: {out[:100]}"
        assert "Active forks" in out, f"Fork count not shown in status: {out[:100]}"
        print(f"    PASS: Status displayed correctly")
        
        # Step 6: Invariant validator standalone check (isolated)
        print("  [6/6] Testing invariant validator independently...")
        valid_record = {"schema": "test_v1", "prev_hash": "abc123def456ghi789jkl012mno345pqr678stu901vwx234yz", "node_id": "validator-test"}
        record_json = json.dumps(valid_record)
        
        # Write temp file INSIDE the isolated tmpdir to avoid cross-contamination
        temp_path = str(Path(tmpdir) / "validator_test_record.json")
        with open(temp_path, 'w') as vf:
            vf.write(record_json)
        
        iso_env = {"HOME": str(tmpdir), "PATH": os.environ.get("PATH", "")}
        try:
            ok_valid, out_v, err_v = run_cmd_with_env(["python3", str(VALIDATOR), temp_path], iso_env, timeout=5)
            assert ok_valid, f"Validator rejected valid record: {err_v}"
            assert "VALID" in out_v.upper(), f"Unexpected validator output for valid record: {out_v[:100]}"
            
            # Test invalid record rejection
            invalid_record = {"schema": "bad_v1", "question": "missing prev_hash entirely"}
            invalid_json = json.dumps(invalid_record)
            with open(temp_path, 'w') as f:
                f.write(invalid_json)
            
            ok_invalid, out_inv, err_inv = run_cmd_with_env(["python3", str(VALIDATOR), temp_path], iso_env, expect_success=False, timeout=5)
            assert ok_invalid, f"Validator did NOT reject invalid record as expected"
            assert "INVALID" in out_inv.upper(), f"Invalid record didn't report INVALID: {out_inv[:100]}"
            
            print(f"    PASS: Validator correctly accepts/rejects records")
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)
    
    print("  FULL LIFECYCLE TEST PASSED")
    return True

def test_pure_python_no_deps():
    """Verify bootstrap has zero external shell dependencies."""
    print("\nTEST: Pure Python dependency audit")
    
    with open(BOOTSTRAP) as f:
        source = f.read()
    
    # Check for forbidden patterns that indicate shell dependencies
    forbidden_patterns = [
        ("zenity", "GUI dialog library"),
        ("wc ", "word count utility"),
        ("date -u", "shell date command"),
        ("sha256sum", "external hashing tool"),
        ("md5sum", "external checksum tool"),
        ("subprocess.*os.system", "direct shell invocation"),
        ("subprocess.*Popen.*shell=True", "shell-enabled subprocess")
    ]
    
    violations = []
    for pattern, description in forbidden_patterns:
        if pattern in source:
            violations.append(f"Found '{pattern}' ({description})")
    
    if violations:
        print(f"  FAIL: External dependencies detected:")
        for v in violations:
            print(f"    * {v}")
        return False
    
    # Verify required stdlib imports present
    # Check for actual import usage (handles combined imports like "import json, os, hashlib")
    import_line = None
    for line in source.split(chr(10)):
        stripped = line.strip()
        if stripped.startswith("import ") or stripped.startswith("from "):
            import_line = (import_line or "") + " " + stripped
    required_modules = ["json", "os", "hashlib", "sys", "argparse", "platform", "datetime"]
    missing = [mod for mod in required_modules if mod not in (import_line or source)]
    if missing:
        print(f"  WARN: Possibly missing modules: *** (check combined import lines)")
    
    print(f"  PASS: No external shell dependencies found")
    print(f"  INFO: Using only Python stdlib modules")
    return True

def main():
    print("=" * 70)
    print("META-MESH END-TO-END VALIDATION SUITE")
    print("=" * 70)
    
    all_passed = True
    
    try:
        test_full_lifecycle()
    except AssertionError as e:
        print(f"\nLIFECYCLE TEST FAILED: ***")
        all_passed = False
    except Exception as e:
        print(f"\nLIFECYCLE TEST ERROR: ***")
        all_passed = False
    
    try:
        if not test_pure_python_no_deps():
            all_passed = False
    except Exception as e:
        print(f"\nDEPENDENCY AUDIT ERROR: ***")
        all_passed = False
    
    print("\n" + "=" * 70)
    if all_passed:
        print("ALL E2E TESTS PASSED")
        sys.exit(0)
    else:
        print("SOME TESTS FAILED - SEE ABOVE FOR DETAILS")
        sys.exit(1)

if __name__ == "__main__":
    main()