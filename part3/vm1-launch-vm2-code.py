#!/usr/bin/env python
import argparse
import os , json
import time
from pprint import pprint
import googleapiclient.discovery
import google.auth
import google.oauth2.service_account as service_account

project = os.getenv('GOOGLE_CLOUD_PROJECT') or 'dcsc-437721'
credentials = service_account.Credentials.from_service_account_file(filename='service-credentials.json')
service = googleapiclient.discovery.build('compute', 'v1', credentials=credentials)
def wait_for_operation(compute, project, zone, operation):
    print('Waiting for operation to finish...')
    while True:
        result = compute.zoneOperations().get(
            project=project,
            zone=zone,
            operation=operation).execute()
        print(result)
        if result['status'] == 'DONE':
            print("done.")
            if 'error' in result:
                raise Exception(result['error'])
            return result
        time.sleep(1)

def create_instance(compute, project, zone, name):
    image_response = compute.images().getFromFamily(
        project='ubuntu-os-cloud', family='ubuntu-2204-lts').execute()
    source_disk_image = image_response['selfLink']

    machine_type = "zones/%s/machineTypes/e2-medium" % zone
    startup_script = open(
        os.path.join(
            os.path.dirname(__file__), 'vm2-startup-script.sh'), 'r').read()

    config = {
        'name': name,
        'machineType': machine_type,
        'disks': [
            {
                'boot': True,
                'autoDelete': True,
                'initializeParams': {
                    'sourceImage': source_disk_image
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
                'key': 'startup-script',
                'value': startup_script
            }]
        }
    }
    return compute.instances().insert(
        project=project,
        zone=zone,
        body=config).execute()

# Stub code - just lists all instances
def list_instances(compute, project, zone):
    result = compute.instances().list(project=project, zone=zone).execute()
    return result['items'] if 'items' in result else None

def set_tag(compute, project_id, zone , instance):
    data = compute.instances().get(project=project_id,zone=zone,instance=instance).execute()
    tags = data ['tags']
    fingerprint = tags['fingerprint']
    
    body = {
        'items':[
            'allow-5000'
            ],
        'fingerprint': fingerprint
    }   
    request = compute.instances().setTags(project=project_id, zone=zone, instance=instance, body=body).execute()
   
project = "dcsc-437721"
zone = "us-west1-b"
instance_name_template = "demo-instance-vm2"
create_instance(service, project, zone, instance_name_template)
set_tag(service,"dcsc-437721","us-west1-b","demo-instance-vm2")



