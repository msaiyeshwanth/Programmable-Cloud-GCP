#!/usr/bin/env python

import argparse
import os
import time

import googleapiclient.discovery
from six.moves import input
from pprint import pprint
from googleapiclient import discovery
import google.auth
from oauth2client.client import GoogleCredentials

credentials, project = google.auth.default()
service = googleapiclient.discovery.build('compute', 'v1', credentials=credentials)
project = 'dcsc-437721'
zone = 'us-west1-b'
disk = 'demo-instance'

snapshot_body = {

    'name' : 'base-snapshot-demoinstance'

}

def wait_for_operation(compute, project, zone, operation):
    print('Waiting for operation to finish...')
    while True:
        result = compute.zoneOperations().get(
            project=project,
            zone=zone,
            operation=operation['name']).execute()

        if result['status'] == 'DONE':
            print(result)
            print("done.")
            if 'error' in result:
                raise Exception(result['error'])
            return result

        time.sleep(1)


def create_instance(compute,project,zone,name,snapshotname): 
    getsourceSnapshot = compute.snapshots().get(project = project , snapshot = snapshotname).execute()
    source_snapshot = getsourceSnapshot['selfLink']
    
    machine_type = "zones/%s/machineTypes/e2-medium" % zone
    startup_script = open(
        os.path.join(
            os.path.dirname(__file__), 'startup-script.sh'), 'r').read()

    config = {
            'name': name,
            'machineType': machine_type,

            'disks': [
                {
                    
                    'boot': True,
                    'autoDelete': True,
                    'initializeParams': {
                        'sourceSnapshot': source_snapshot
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

request = service.disks().createSnapshot(project = project, zone = zone , disk = disk , body = snapshot_body)
response = request.execute()
    


time_list = []
name1 = 'demo-instance1'
name2 = 'demo-instance2'
name3 = 'demo-instance3'


t0 = time.time()
operation = create_instance(service,project,zone,name1,snapshot_body['name'])

wait_for_operation(service,project,zone,operation)
t1 = time.time()
diff1 = t1 - t0
time_list.append(diff1)

t2 = time.time()
operation2 = create_instance(service,project,zone,name2,snapshot_body['name'])
wait_for_operation(service,project,zone,operation2)
t3 = time.time()
diff2 = t3 - t2
time_list.append(diff2)

t4 = time.time()
operation3 = create_instance(service,project,zone,name3,snapshot_body['name'])
wait_for_operation(service,project,zone,operation3)
t5 = time.time()
diff3 = t5 - t4
time_list.append(diff3)



with open('TIMING.md', 'w') as f:
    for index, item in enumerate(time_list, start=1):
        line = f"demo-instance{index}: {item:.2f} seconds\n"
        f.write(line)
        print(line.strip()) 