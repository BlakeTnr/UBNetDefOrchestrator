import typer
import Proxmox
import proxmoxer
from rich import print

app = typer.Typer()

def get_isos_on_host(proxmoxInstance, node):
    node = proxmoxInstance.nodes(node)
    storage = node.storage('local').content.get()
    return storage

def host_has_isos(proxmoxInstance, node, isos):
    isosonhost = get_isos_on_host(proxmoxInstance, node)
    
    for iso in isos:
        if(iso == 'none'):
            continue

        found = False
        for isoonhost in isosonhost:
            if(iso == isoonhost['volid']):
                found = True
                break
        
        if not found:
            return False
    return True
        

# chat generated
def get_all_cds_on_vmconfig(vmconfig: dict) -> list[str]:
    cds = []
    for key, value in vmconfig.items():
        if key.startswith("ide") and isinstance(value, str):
            cds.append(value.split(",")[0])  # take part before the first comma
    return cds

# chat generated
def get_all_cds_on_vmconfig_dict(vmconfig: dict) -> list[str]:
    cds = {}
    for key, value in vmconfig.items():
        if key.startswith("ide") and isinstance(value, str):
            cds[key] = value.split(",")[0]  # take part before the first comma
    return cds

@app.callback(invoke_without_command=True)
def migrate_callback(fromnode, tonode, host, username, password, realm="pve"):
    proxmoxInstance: proxmoxer.ProxmoxAPI = Proxmox.get_proxmox_instance(host, username, password)

    node = proxmoxInstance.nodes(fromnode)
    
    # node.migrateall.post(node=fromnode, target=tonode)

    vms = node.qemu.get()

    print(f"Running ISO check")
    for vm in vms:
        vmid = vm['vmid']
        # print(node.qemu(vmid).config.get())
        cds = get_all_cds_on_vmconfig(node.qemu(vmid).config.get())
        has = host_has_isos(proxmoxInstance, tonode, cds)
        print(has)
        if not has:
            raise Exception(f"Missing iso '{cds}' on host")

    print(f"Migrating")
    vmdisks = {}
    for vm in vms:
        if(vm['vmid'] != 269):
            continue

        config = node.qemu(vm['vmid']).config.get()
        cds_dict = get_all_cds_on_vmconfig_dict(config)
        vmdisks[vm['vmid']] = cds_dict

        cds_none = cds_dict.copy()
        for cd in cds_none:
            cds_none[cd] = "none"
        
        
        node.qemu(vm['vmid']).config.put(**cds_none)
        node.qemu(vm['vmid']).migrate.post(target=tonode)
    
    print(vmdisks)
    
    typer.prompt("Done migrating yet?")

    for key, value in vmdisks.items():
        withmedia = {}
        for idename, disk in value.items():
            withmedia[idename] = disk + ",media=cdrom"
        proxmoxInstance.nodes(tonode).qemu(key).config.put(**withmedia)

    vmids = []
    for vm in vms:
        vmid = vm['vmid']
        vmids.append(vmid)
    print(vmids)

        # print(node.qemu(vmid).config.get())
        # vm.migrate()

    # print(vms)
    # node.qemu(vmid)