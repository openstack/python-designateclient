# Licensed under the Apache License, Version 2.0 (the "License"); you may
# not use this file except in compliance with the License. You may obtain
# a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS, WITHOUT
# WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the
# License for the specific language governing permissions and limitations
# under the License.

import os
import tempfile
from unittest import mock

from osc_lib import exceptions as osc_exc
from osc_lib.tests import utils

from designateclient.tests.osc import resources
from designateclient.v2 import base
from designateclient.v2.cli import zones


class TestDesignateCreateZone(utils.TestCommand):
    def setUp(self):
        super().setUp()
        self.app.client_manager.dns = mock.MagicMock()
        self.cmd = zones.CreateZoneCommand(self.app, None)
        self.dns_client = self.app.client_manager.dns

    def test_create_zone(self):
        arg_list = [
            'example.devstack.org.',
            '--email', 'fake@devstack.org',
        ]
        verify_args = [
            ('name', 'example.devstack.org.'),
            ('email', 'fake@devstack.org'),
        ]

        body = resources.load('zone_create')
        self.dns_client.zones.create.return_value = body

        parsed_args = self.check_parser(self.cmd, arg_list, verify_args)
        columns, data = self.cmd.take_action(parsed_args)

        results = list(data)

        self.assertEqual(17, len(results))

    def test_create_zone_with_pool_id(self):
        pool_id = '794ccc2c-d751-44fe-b57f-8894c9f5c842'
        arg_list = [
            'example.devstack.org.',
            '--email', 'fake@devstack.org',
            '--pool-id', pool_id,
        ]
        verify_args = [
            ('name', 'example.devstack.org.'),
            ('email', 'fake@devstack.org'),
            ('pool_id', pool_id),
        ]

        body = resources.load('zone_create')
        self.dns_client.zones.create.return_value = body

        parsed_args = self.check_parser(self.cmd, arg_list, verify_args)
        self.cmd.take_action(parsed_args)

        self.dns_client.zones.create.assert_called_once_with(
            'example.devstack.org.', 'PRIMARY',
            email='fake@devstack.org',
            attributes={'pool_id': pool_id},
        )

    def test_create_primary_zone_no_email(self):
        arg_list = [
            'example.devstack.org.',
        ]
        verify_args = [
            ('name', 'example.devstack.org.'),
        ]

        parsed_args = self.check_parser(self.cmd, arg_list, verify_args)
        exc = self.assertRaises(
            osc_exc.CommandError,
            self.cmd.take_action,
            parsed_args,
        )
        self.assertIn("Zone type PRIMARY requires --email", str(exc))


class TestDesignateImportZone(utils.TestCommand):
    def setUp(self):
        super().setUp()
        self.app.client_manager.dns = mock.MagicMock()
        self.cmd = zones.ImportZoneCommand(self.app, None)
        self.dns_client = self.app.client_manager.dns

        fd, self.zone_file = tempfile.mkstemp(suffix='.zone')
        self.addCleanup(os.remove, self.zone_file)
        with os.fdopen(fd, 'w') as f:
            f.write('$ORIGIN example.devstack.org.\n')

    def test_import_zone_with_pool_id(self):
        pool_id = '794ccc2c-d751-44fe-b57f-8894c9f5c842'
        arg_list = [
            self.zone_file,
            '--pool-id', pool_id,
        ]
        verify_args = [
            ('zone_file_path', self.zone_file),
            ('pool_id', pool_id),
        ]

        self.dns_client.zone_imports.create.return_value = {'id': 'fake-id'}

        parsed_args = self.check_parser(self.cmd, arg_list, verify_args)
        self.cmd.take_action(parsed_args)

        self.dns_client.zone_imports.create.assert_called_once_with(
            '$ORIGIN example.devstack.org.\n',
            {'pool_id': pool_id},
        )

    def test_import_zone_with_old_pool_id(self):
        # Make sure --pool_id still works
        pool_id = '794ccc2c-d751-44fe-b57f-8894c9f5c842'
        arg_list = [
            self.zone_file,
            '--pool_id', pool_id,
        ]
        verify_args = [
            ('zone_file_path', self.zone_file),
            ('pool_id', pool_id),
        ]

        self.dns_client.zone_imports.create.return_value = {'id': 'fake-id'}

        parsed_args = self.check_parser(self.cmd, arg_list, verify_args)
        self.cmd.take_action(parsed_args)

        self.dns_client.zone_imports.create.assert_called_once_with(
            '$ORIGIN example.devstack.org.\n',
            {'pool_id': pool_id},
        )

class TestDesignateListZones(utils.TestCommand):
    def setUp(self):
        super().setUp()
        self.app.client_manager.dns = mock.MagicMock()
        self.cmd = zones.ListZonesCommand(self.app, None)
        self.dns_client = self.app.client_manager.dns

    def test_list_zones(self):
        arg_list = []
        verify_args = []

        body = resources.load('zone_list')
        result = base.DesignateList()
        result.extend(body['zones'])

        self.dns_client.zones.list.return_value = result

        parsed_args = self.check_parser(self.cmd, arg_list, verify_args)
        columns, data = self.cmd.take_action(parsed_args)

        results = list(data)

        self.assertEqual(2, len(results))

    def test_list_zones_with_long_option(self):
        arg_list = ['--long']
        verify_args = [('long', True)]

        body = resources.load('zone_list')
        result = base.DesignateList()
        result.extend(body['zones'])

        self.dns_client.zones.list.return_value = result

        parsed_args = self.check_parser(self.cmd, arg_list, verify_args)
        columns, data = self.cmd.take_action(parsed_args)

        self.assertIn('ttl', columns)
        self.assertIn('pool_id', columns)
        self.assertIn('email', columns)
        self.assertIn('attributes', columns)
        self.assertIn('masters', columns)
