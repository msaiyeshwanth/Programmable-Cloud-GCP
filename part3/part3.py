#!/usr/bin/env python

import argparse
import os
import time

import googleapiclient.discovery
from six.moves import input
from pprint import pprint
from googleapiclient import discovery
from oauth2client.client import GoogleCredentials

def list_instances(compute, project, zone):
    result = compute.instances().list(project=project, zone=zone).execute()
    return result['items'] if 'items' in result else None

def create_instance(compute, project, zone, name):
    image_response = compute.images().getFromFamily(
        project='ubuntu-os-cloud', family='ubuntu-2204-lts').execute()
    source_disk_image = image_response['selfLink']

    machine_type = "zones/%s/machineTypes/e2-medium" % zone
    startup_script = open(
        os.path.join(
            os.path.dirname(__file__), 'vm1-startup-script.sh'), 'r').read()
    
    vm2_startup_script = open(
        os.path.join(
            os.path.dirname(__file__), 'vm2-startup-script.sh'), 'r').read()
    
    vm1_launch_vm2_code = open(
        os.path.join(
            os.path.dirname(__file__), 'vm1-launch-vm2-code.py'), 'r').read()

    server_credentials = open(
        os.path.join(
            os.path.dirname(__file__), 'service-credentials.json'), 'r').read()

    config = {
        'name': name,
        'machineType': machine_type,

        'disks': [
            {
                
                'boot': True,
                'autoDelete': True,
                'initializeParams': {
                    'sourceImage': source_disk_image,
                    
                    
                }
            }
        ],

        'networkInterfaces': [{
            'network': 'global/networks/default',
            'accessConfigs': [
                {'type': 'ONE_TO_ONE_NAT', 'name': 'External NAT'}
            ]
        }],

        'serviceAccounts': [{
            'email': 'default',
            'scopes': [
                'https://www.googleapis.com/auth/devstorage.read_write',
                'https://www.googleapis.com/auth/logging.write'
            ]
        }],

        'metadata': {
            'items': [{
               
                'key': 'service-credentials',
                'value': server_credentials

                }, 
            {

                'key': 'startup-script',
                'value': startup_script
            },
            {
                'key': 'vm2-startup-script',
                'value': vm2_startup_script
            },
            {
                'key': 'vm1-launch-vm2-code',
                'value': vm1_launch_vm2_code
            }]
        }
    }
    
    return compute.instances().insert(
        project=project,
        zone=zone,
        body=config).execute()

def wait_for_operation(compute, project, zone, operation):
    print('Waiting for operation to finish...')
    while True:
        result = compute.zoneOperations().get(
            project=project,
            zone=zone,
            operation=operation).execute()

        if result['status'] == 'DONE':
            print("done.")
            if 'error' in result:
                raise Exception(result['error'])
            return result

        time.sleep(1)

def main(project, zone, instance_name, wait=True):
    compute = googleapiclient.discovery.build('compute', 'v1')

    print('Creating instance.')

    operation = create_instance(compute, project, zone, instance_name)
    wait_for_operation(compute, project, zone, operation['name'])

    instances = list_instances(compute, project, zone)

    print('Instances in project %s and zone %s:' % (project, zone))
    for instance in instances:
        print(instance['networkInterfaces'])
        print(' - ' + instance['name'])

    print(f"'{instance['name']}' created.")

if __name__ == '__main__':
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('project_id', help='Your Google Cloud project ID.')    
    parser.add_argument(
        '--zone',
        default='us-west1-b',
        help='Compute Engine zone to deploy to.')
    parser.add_argument(
        '--name', default='demo-instance-vm1', help='New instance name.')

    args = parser.parse_args()
    credentials = GoogleCredentials.get_application_default()

    service = discovery.build('compute', 'v1', credentials=credentials)

    project = 'dcsc-437721'
    zone = 'us-west1-b'
    instance = 'demo-instance-vm1'
    firewall_body = {
    "name": "allow-5000",
    "allowed": [
        {
        "IPProtocol": "tcp",
        "ports": [
            "5000"
        ],
        "targetTags": [
            "allow-5000"
        ],
        }
    ],
    }

    list_of_firewalls = service.firewalls().list(project=project)
    firewalls_list = list_of_firewalls.execute()
    firewall_name_list = []
    for firewall in firewalls_list['items']:
        firewall_name_list.append(firewall['name'])
    if("allow-5000" not in firewall_name_list):
        request = service.firewalls().insert(project=project, body=firewall_body)
        response = request.execute()
        pprint(response)
    else:
        pprint("allow-5000 is already there in the list.")

    main(args.project_id, args.zone, args.name)
    get_request = service.instances().get(project=project, zone=zone, instance=instance)
    get_response = get_request.execute()
    val = get_response['tags']['fingerprint']

    tags_body = {
        "items": [
            "allow-5000"
        ],
        "fingerprint" : val
    }

    set_tag_request = service.instances().setTags(project=project, zone=zone, instance=instance,body = tags_body)
    set_tag_response = set_tag_request.execute()
    print("Your VM '{}' link is: http://{}:5000".format(instance, get_response['networkInterfaces'][0]['accessConfigs'][0]['natIP']))
