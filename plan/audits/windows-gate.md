# Windows gate audit (T40)

Goal G1: run the whole gate on the Windows VM (`tools/windows_vm.sh --all`) and list each failing test file.

## Status

Not run yet. On this machine `tools/windows_vm.sh --all` stops at setup:

    windows_vm: no ssh key at /home/rycs/.local/share/windows-vm/key (WINDOWS_VM_KEY): no Windows VM to use

There is no `windows-vm` Docker container and no `~/.local/share/windows-vm/` (key, known_hosts).
The script never creates a VM, so a person has to set one up (Windows container with sshd, Python, git;
key at `~/.local/share/windows-vm/key`, ssh on 127.0.0.1:2222 as `runner`).

## Failing test files

(to fill in once the VM exists)
