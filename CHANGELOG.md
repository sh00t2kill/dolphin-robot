# Changelog

## v1.0.27

- Keep the stored Cognito login unless Cognito returns `NotAuthorizedException`; a network, timeout, or other non-auth failure retries instead of forcing a new OTP. Thanks to [@daaknes](https://github.com/daaknes) in [#318](https://github.com/sh00t2kill/dolphin-robot/pull/318), fixing [#296](https://github.com/sh00t2kill/dolphin-robot/issues/296) reported by [@cnotin](https://github.com/cnotin).
- On an old HTTP 401, expire only the IdToken and refresh it with the stored refresh token ([#318](https://github.com/sh00t2kill/dolphin-robot/pull/318) by [@daaknes](https://github.com/daaknes)).
- Start Home Assistant reauthentication without awaiting `async_start_reauth`. Thanks to [@daaknes](https://github.com/daaknes) in [#318](https://github.com/sh00t2kill/dolphin-robot/pull/318) and [@derekclapham](https://github.com/derekclapham) in [#300](https://github.com/sh00t2kill/dolphin-robot/pull/300).
- Tests and the temporary-outage note follow [@cnotin](https://github.com/cnotin) in [#298](https://github.com/sh00t2kill/dolphin-robot/pull/298).
- Redact Cognito tokens and AWS credentials in logs. Thanks to [@sebr](https://github.com/sebr) in [#313](https://github.com/sh00t2kill/dolphin-robot/pull/313).
- Robot updates no longer lag after a clean mode change. Thanks to [@sebr](https://github.com/sebr) in [#308](https://github.com/sh00t2kill/dolphin-robot/pull/308).
- Show Cycle Time and Cycle Time Left in hours and minutes. Thanks to [@sebr](https://github.com/sebr) in [#312](https://github.com/sh00t2kill/dolphin-robot/pull/312).
- Show the robot's model and firmware, with the power supply as its own device, including power-supply connectivity and marking the robot unavailable while the power supply is offline. Thanks to [@sebr](https://github.com/sebr) in [#311](https://github.com/sh00t2kill/dolphin-robot/pull/311).
- Each clean mode keeps its own duration. Starting a clean copies that duration into the Cycle Time number, which is what init sends. Changing Cycle Time after the start is sent for this cycle and does not change the mode duration.
- The vacuum lists the clean modes the robot supports and adds Full coverage (`stairs`). Thanks to [@sebr](https://github.com/sebr) in [#315](https://github.com/sh00t2kill/dolphin-robot/pull/315), fixing [#304](https://github.com/sh00t2kill/dolphin-robot/issues/304).
- Fix hassfest and HACS validation. Thanks to [@sebr](https://github.com/sebr) in [#306](https://github.com/sh00t2kill/dolphin-robot/pull/306).
- Fix the Filter Status icon, add the Status error translation, and show LED Intensity as a percentage. Thanks to [@sebr](https://github.com/sebr) in [#307](https://github.com/sh00t2kill/dolphin-robot/pull/307).
- Remove the vacuum Locate action. The LED light entity turns the robot light on and off. Thanks to [@sebr](https://github.com/sebr) in [#309](https://github.com/sh00t2kill/dolphin-robot/pull/309).
- Remove the battery sensor, which always showed 100%. Thanks to [@sebr](https://github.com/sebr) in [#310](https://github.com/sh00t2kill/dolphin-robot/pull/310).
- Add `mydolphin_plus.start_cleaning` to start a cycle in a chosen clean mode, including Full coverage. Thanks to [@derekclapham](https://github.com/derekclapham) in [#301](https://github.com/sh00t2kill/dolphin-robot/pull/301).
- Add a Reset Filter Indicator button that clears the filter bag indication. Thanks to [@briansteven](https://github.com/briansteven) in [#302](https://github.com/sh00t2kill/dolphin-robot/pull/302), for [#160](https://github.com/sh00t2kill/dolphin-robot/issues/160).
- Add a Refresh Temperature button for M700 cleaners, including an OTP profile with no robot family. Automatic requests are limited to every 10 minutes, and the reported time comes from the power supply measurement. Thanks to [@dlucre](https://github.com/dlucre) in [#305](https://github.com/sh00t2kill/dolphin-robot/pull/305), for [#281](https://github.com/sh00t2kill/dolphin-robot/issues/281).

## v1.0.26

- Use vacuum `activity` instead of `state` for start and pause actions (Home Assistant 2026.x forward compatibility)
- Align HACS metadata with the integration manifest: Cloud Push `iot_class` and minimum Home Assistant 2026.1.0
- Correct `vacuum_state` return type to `VacuumActivity` in system details
- Schedule connectivity status handlers with `hass.async_create_task` instead of `loop.create_task().__await__()`
- Remove unused legacy schedule service schema module

## v1.0.26b3

- Fix pause control so active robots send the power-off command instead of only acting while docked
- Update config entry unload and removal handling for newer Home Assistant lifecycle behavior
- Remove deprecated config flow connection class usage and rely on manifest `iot_class`
- Use Home Assistant's managed options flow config entry access
- Add French translation support
- Fix AWS credential refresh when the last fetch timestamp is missing

## v1.0.26b2

- Preserve stored Cognito tokens across Home Assistant restarts when cached AWS IoT credentials expire
- Clear only stale AWS credential cache metadata so the integration can refresh credentials without forcing reauthentication

## v1.0.26b1

- Merge pull request [#270](https://github.com/sh00t2kill/dolphin-robot/pull/270) from `yumlevi/cognito-otp-login`
- Replace login flow with Cognito OTP login flow
- Add Home Assistant native reauthentication flow for expired or invalid credentials
- Trigger linked reauth prompt when refresh token is missing/expired, including for users upgrading from versions earlier than OTP support

## v1.0.25

- Fix AWS token generation errors for users upgrading from older versions
  - Resolves "Value cannot be null. Parameter name: s" error
  - Resolves "The input is not a valid Base-64 string" error
  - Automatically fetch missing motor unit serial for upgraded installations
- Ensure token fetching works properly for all upgraded installations
- Add validation to prevent encryption of null/empty motor unit serial values
- Add validation to prevent API calls with invalid or missing AWS tokens
- Prevent clearing the motor serial number when reset_login_details
- Fix payload handling in AWS token generation when 401 errors occur
- Refactor AWSClient to include callback for real-time MQTT data updates
- Add credential validation in ConfigManager
- Enhance connectivity status handling and improve API response validation
- Add MQTT update debouncing documentation
- Add workflows and entities documentation

## v1.0.25b5

- Fix payload handling in AWS token generation when 401 errors occur
- Refactor AWSClient to include callback for real-time MQTT data updates
- Add credential validation in ConfigManager
- Enhance connectivity status handling and improve API response validation
- Add MQTT update debouncing documentation
- Add workflows and entities documentation

## v1.0.25b4

- Prevent clearing the motor serial number when reset_login_details

## v1.0.25b3

- Add validation to prevent API calls with invalid or missing AWS tokens

## v1.0.25b2

- Ensure token fetching works properly for all upgraded installations

## v1.0.25b1

- Fix AWS token generation errors for users upgrading from older versions
  - Resolves "Value cannot be null. Parameter name: s" error
  - Resolves "The input is not a valid Base-64 string" error
  - Automatically fetch missing motor unit serial for upgraded installations
- Add validation to prevent encryption of null/empty motor unit serial values

## v1.0.24

- Implement exponential backoff for reconnection attempts to prevent aggressive retries
  - Initial retry after 1 minute, increasing to 2, 4, 8, and maximum 15 minutes
  - Reduces server load during extended connection issues
- Add AWS IoT credential caching with 2-hour validity
  - Credentials are cached and reused for 1h50m after successful fetch
  - Eliminates redundant token API calls when credentials are still valid
- Implement rate limiting for token endpoint calls
  - Minimum 5-minute interval between token API requests
  - Protects against API rate limiting during recurring disconnection issues
- Reduce token API calls from ~20-30 per hour during outages to ~1 per hour maximum
- Fix excessive API calls to Maytronics token endpoint during recurring disconnections
- Fix integration-version header value

## v1.0.23

- Remove navigate service (`mydolphin_plus.navigate`)
- Remove exit navigation service (`mydolphin_plus.exit_navigation`)
- Add Remote entity allowing to control and turn off control using a virtual joystick
  - Provides virtual joystick interface for manual robot navigation
  - Supports 5 joystick directions: stop, forward, backward, left, right
  - Uses standard Home Assistant remote entity with activity feature
  - Replaces the old custom navigate services with native HA functionality
  - Enables precise manual control of robot movement via UI or automation

## v1.0.22

- Fix deprecated `battery_icon` property in vacuum entity (resolves [#249](https://github.com/sh00t2kill/dolphin-robot/issues/249))
- Add dedicated battery sensor with proper device class (`SensorDeviceClass.BATTERY`)
- Remove hardcoded battery level from vacuum entity
- Fix deprecated vacuum state constants (STATE_DOCKED, STATE_CLEANING, STATE_ERROR, STATE_RETURNING)
- Replace deprecated constants with VacuumActivity enum for Home Assistant 2026.1 compatibility
- Update imports in coordinator.py and system_details.py to use VacuumActivity
- Fix vacuum entity to use activity property instead of direct state setting (resolves [#250](https://github.com/sh00t2kill/dolphin-robot/issues/250))
- Add VacuumActivity enum support for proper vacuum state management
- Fix API response handling to prevent 'str' object has no attribute 'get' error
- Add type checking for login API response to handle string responses gracefully
- Update manifest.json with integration metadata and version bump
- Resolves deprecation warnings for Home Assistant 2026.8 compatibility

## v1.0.21

- Initialize data using `async_request_refresh` instead of `async_config_entry_first_refresh` to remove warning message
- Remove reset password parameter in configuration

## v1.0.20

- Fix navigation service schema [#223](https://github.com/sh00t2kill/dolphin-robot/issues/223)

## v1.0.19

- Adjust vacuum state to HA v2025.1 standard and support docked, cleaning, returning (cleaning + pickup mode) and error
- Replace vacuum STOP service with PAUSE service
- Refactor service declaration to use HA services instead of local

## v1.0.18

- Change interval of calling API to once an hour (instead of a minute)
- Change interval of calling publishing websocket message to every 5 minutes (instead of 30 seconds)
- Add status of connectivity - Expired Token to reset all tokens once HTTP Error 401 is being returned by the API
- Remove duplicate names of constants and duplicate storage of parameters
- Validate AWS token is being generated as valid base64 token instead retry mechanism of get token API (another deduction of calls to API from 5 to single)
- Align test API to the same standard of configuration storage of HA
- Clean entity creation / update log (no actions within logged data)

## v1.0.17

- Optimized login request and store tokens to avoid abuse of the login API

  [#221 - Thousands of requests Maytronics login API per user](https://github.com/sh00t2kill/dolphin-robot/issues/2211)

  [HA #117751 - Block older versions of custom integration mydolphin_plus since they cause crashes](https://github.com/home-assistant/core/pull/117751)

## v1.0.16

- Add email validation on setup and every startup
- Add reset account password flow from setup or configure (when integration already connected but OTP is required)
- Refactor new client initialization process to non-blocking call
- Improved log messages of status changes
- Removed vacuum actions
  - Turn on - not supported
  - Turn off - not supported
  - Pause - acts as stop, calls stop, no need for duplicate functionality
  - Toggle - Non turn on / off, no need
- Clean unused constants
- Refactor calculated status
  - Move to dedicated class
  - Adjust tests
  - Remove on state, instead introduce idle state, off state remain

| Power Supply State | Robot State                                         | Calculated State |
| ------------------ | --------------------------------------------------- | ---------------- |
| error              | \*                                                  | error            |
| \*                 | fault                                               | error            |
| holdDelay          | notConnected, programming, init. scanning, finished | holddelay        |
| holdWeekly         | notConnected, programming, init. scanning, finished | holdweekly       |
| on                 | init                                                | init             |
| on                 | programming, scanning                               | cleaning         |
| programming        | notConnected, init, scanning                        | cleaning         |
| programming        | programming                                         | programming      |
| programming        | finished                                            | off              |
| off                | \* (but fault)                                      | off              |

Unmatched matching, will be treated as off.

## v1.0.15

- Remove startup blocking call
- Improve reconnect process (cool-down between attempts)
- Handle timeouts as managed failure instead of general failure
- Ignore update request when the connection is not established
- Improved log messages of status changes

## v1.0.14

- Fix reset configuration on integration unload (HA restart)
- Fix support for temperature sensor only for M700
- Fix "detected blocking call to open inside the event loop by custom integration" error

## v1.0.13

- Fix reconnect process
- Fix threadsafe warning log messages
- Fix color more error log messages

## v1.0.13b2

- Remove typo of args in AWS client message handling

## v1.0.13b1

- Remove typo of args in AWS client message handling

## v1.0.13b0

- Add threadsafe handling for set status
- Add safe block for AWS client termination process
- Fix color mode warning on startup

## v1.0.12

- Fix light support modes warning
- Fix StrEnum warning
- Add thread safe handling for callbacks from AWS IoT client
- Remove sleep between terminating websocket connection and creating new one

## v1.0.11

- Fix IOT Broker disconnect

## v1.0.10

- Update manifest requirements to use only AWS IoT Device SDK v2
- Fix parameter of callback to the right convention
- Fix AWS IoT MQTT publish message validation and QoS
- Change clean_session parameter to start a new session on every attempt to connect
- Set the AWS Client ID to the entry ID instead of randomize on every attempt to connect
- Set message being sent while publishing empty message to empty JSON instead of empty string
- Switch publish to fully async implementation

## v1.0.9

- Upgrade AWS IoT Device SDK to v2

## v1.0.8

_Minimum HA Version: 2024.1.0b0_

- Set minimum HA version for component to 2024.1.0b0

## v1.0.7

_Minimum HA Version: 2024.1.0_

- Adjust code to HA 2024.1.0

## v1.0.6

- Redact sensitive information from diagnostic file

## v1.0.5

- Fix error while trying to parse AWS message

## v1.0.4

- Fix dynamic reporting into AWS Client data
- Fix reset data of robot type, is busy, turn on count and timezone reporting when message of pwsState doesn't contain data
- Reconnect when API returns 401 or 403 error code

## v1.0.3

- Improve AWS client connection recovery process (unsubscribe topics and disconnect before trying to connect again)
- Refactor password encryption flow
- Refactor integration loading (will be loaded only after HA is loaded, re-load will be performed immediately)
- Add to integration unload call to unsubscribe AWS client topics
- Integration setup
  - Add support for edit integration details
  - Add title to the form (Add / Edit), will set the integration name

## v1.0.2

- Breaking change: Renamed sensor of `Main Unit Status` to `Power Supply Status`
- Support for defining entities according to robot family (All, M600, M700)
- Add `Temperature` sensor for M700
- Add `Robot Error` and `Power Supply Error` sensors
  - Presents error only when related to latest cycle (if error is available in data and not related to latest, treat as no-error)
  - Fires event `mydolphin_plus_error`
- Add feature to translation tool to complete gaps of missing translations with default values surrounded by asterisks (\*)

## v1.0.1

- Breaking Change: Schedules removed (Sensors and services)
- Add clean mode number component to set cycle time (minutes) per clean mode, defaults:
  - Regular (all): 120
  - Fast mode (fast): 60
  - Floor only (floor): 120
  - Water line (water): 120
  - Ultra clean (ultra): 120
  - Pickup (pickup): 5
- Store clean mode cycle time in configuration file (per integration)
- Starting clean uses clean cycle time configuration
- Turn on / Start actions will start according to fan speed, default if not set: Regular (all)

## v1.0.0

- Fix actions (functionality, translations and attach to relevant services)
  - Turn off
  - Stop
  - Pickup (return to dock / home)
  - Set fan mode (change clean mode)
  - Navigate (integration service)
  - Stop navigation (integration service)
- Improve API test util
- Removed schedule delay / daily services (all functionality of robot available from integration, please use HA automation)

## v0.4.7

- Fix binary sensor loading
- Fix support for entities names
- Set default robot name when empty to "MyDolphin Plus"

## v0.4.6

- Italian translation by [@tigers75](https://github.com/tigers75)
- Asynchronous device loading

## v0.4.5

- Add support to translate names of all components
- Fix parameters for read temperature request

## v0.4.4

**Breaking Change**

This version changes the approach of extracting encryption key,
If the following error message available in log, please follow its instructions:

```log
ERROR (MainThread) [custom_components.mydolphin_plus.managers.config_manager] Invalid encryption key, Please follow instructions in https://github.com/sh00t2kill/dolphin-robot#invalid-token
```

**Changes:**

- Fix unknown error while setting up integration

## v0.4.3

- Jumping version

## v0.4.2

- Fix integration setup process

## v0.4.1

- Fix integration setup process

## v0.4.0

- Refactor code to support HA coordinator
- Improve reconnection when AWS Broker gets disconnected
- Remove integration options (Edit configuration)
- Improve diagnostic data
- New components
  - Sensor: Clean Mode
  - Sensor: Cycle Count
  - Sensor: Main Unit Status
  - Sensor: Robot Status
  - Sensor: Robot Type
  - Sensor: RSSI
  - Sensor: Network Name
  - Sensor: Status (Calculated Status)
  - Number: LED Intensity
- Support translation for
  - Vacuum: Fan Speed
  - Sensor: Filter Status
  - Sensor: Robot Status
  - Sensor: Main Unit Status
  - Sensor: Clean Mode
  - Sensor: Status
  - Select: LED Mode

## v0.3.4

- Fix error upon restart caused by attempt to handle message from AWS MQTT Broker during restart of HA
- Fix Cycle Time sensor to represent minutes of the current program
- Fix Cycle Time Left sensor to represent seconds left for the current program to be completed
- Remove debugging API
- Add diagnostics support (Settings -> Devices & Services -> MyDolphin Plus -> 3 dots menu -> Download diagnostics)
- Fix LED Mode select values

## v0.3.3

- Add AWS Broker disconnection recovery process
- Collect the Motor Unit Serial Number from API instead of try to calculate it

## v0.3.2

- Fix Filter Bag sensor
- Core fix: wrongfully reported logs of entities getting updated when no update perform
- Replaced `store debug data` switch and the feature of storing debug data to `/config/.storage` with debug API

**Endpoints**

| Endpoint Name                      | Method | Description                                                                                         |
| ---------------------------------- | ------ | --------------------------------------------------------------------------------------------------- |
| /api/mydolphin_plus/list           | GET    | List all the endpoints available (supporting multiple integrations), available once for integration |
| /api/mydolphin_plus/{ENTRY_ID}/api | GET    | JSON of all raw data from the MyDolphin Plus API, per integration                                   |
| /api/mydolphin_plus/{ENTRY_ID}/ws  | GET    | JSON of all raw data from the MyDolphin Plus WebSocket, per integration                             |

**Authentication: Requires long-living token from HA**

## v0.3.1

- Core alignment
- Constants cleanup
- Add retry mechanism for AWS token encryption process
- Fix get token API (API changed and new one requires encryption of data) [#76](https://github.com/sh00t2kill/dolphin-robot/issues/76)
- Add generate AWS token test file
- Store encrypted data within config file to avoid re-generating the file on every startup

## v0.3.0

- Fix deleting components when being removed, wrong parameter was sent to be deleted
- Update `core` to latest
- Separate API and WS to different classes
- Separate timers of update entities and data
- Update time remaining value

## v0.2.4

- IOT Class (`iot_class`) changed to `cloud_push`
- Removed time from cleaning mode select HA component (select, translations and services)
- Major refactor of HA Manager, Entity Manager and API (code cleanup)
- AWS IOT Broker works with asynchronous operations
- Publish all messages with QOS=1 (At least once)
- Add AWS Broker status binary sensor
- Override Time Left to 0 when robot is not cleaning
- Send explicit OFF command when toggling robot to off
- Vacuum state is being calculated from both states of head unit and the robot
- Add vacuum entity, replacing:
  - Cleaning mode select
  - Connection binary sensor
  - Power switch
  - All services
- Add locate to vacuum
- Major refactor to `Core`
  - all components are now part of the `Core`
  - Implementation should be done only in API, HA Manager and Configuration Manager
- Added `init` to vacuum state to show something is happening when a cycle is started
- Add {Robot Name} Store Debug Data switch - allows to set whether to store API and WebSocket the latest data for debugging
- Separate API / WS classes
- Separate timers for API / WS and Entities update

## v0.2.3

- Fix core issue while deleting entities

## v0.2.2

- Fix initialization order of API

## v0.2.1

- Fix cycle time left sensor - didn't take new vacuum states into account
- Fix storage API in case file doesn't exist
- Fix initialization order of API
- Removed unused files and code
- Core protect unsupported domains
- IOT Class (`iot_class`) changed to `cloud_push`

## v0.2.0

- Add vacuum start,stop,locate,pause service calls

  - `start` is equivalent to `turn_on` (ie start a cleaning cycle)
  - `stop` and `pause` are equivalent to `turn_off` (ie stop a cleaning cycle)
  - locate turns the LED on for 10 seconds and off again

- Major refactor to `Core`

  - all components are now part of the `Core`
  - Implementation should be done only in API, HA Manager and Configuration Manager

- Remapped vacuum status for each action - turn on, turn off, toggle, start, stop, pause

## v0.1.0

- Major refactor of HA Manager, Entity Manager and API (code cleanup)
- AWS IOT Broker works with asynchronous operations
- Publish all messages with QOS=1 (At least once)
- Add AWS Broker status binary sensor
- Override Time Left to 0 when robot is not cleaning
- Send explicit OFF command when toggling robot to off
- Vacuum state is being calculated from both states of head unit and the robot
- Add vacuum entity, replacing:
  - Cleaning mode select
  - Connection binary sensor
  - Power switch
  - All services

## v0.0.9

- Removed time from cleaning mode select HA component (select, translations and services)
- Moved the off_states of switch to constants

## v0.0.8

- Add a list of relevant states that also determine if a robot is not actively cleaning
- Added MyDolphin Plus to the standard HACS repo

## v0.0.7

- Cycle left time sensor: Add attribute of expected end time
- API: Add logs for server version, time and diff (compared to local time)
- API: change AWS connectivity request parameter of now, from UTC to local time
- API: Add connection validation on each step of the initialization process (for better debugging)

## v0.0.6

- Changed LED `switch` to `light` component

## v0.0.5

- Update the HA when `$aws/things/SERIAL/shadow/update/accepted` event received
- Fix `select` and `switch` state extraction
- Implement and test the following actions:
  - Power on / off
  - Led on / off
  - Lef mode
  - Cleaning mode

## v0.0.4

- HA is working with all components as READONLY (action not tested yet)

## v0.0.3

- Update todo in [README](README.md)
- Update `service.yaml`
- On load call topic `$aws/things/SERIAL/shadow/get` to load all details, this simulates loading the mobile app
- Add `get_accept.jsonc` file example file with all data being collected as part of `api.initialize` or `api.async_update` from MQTT
- Changed sensor `Connection Type` to binary_sensor of `Connection`
- Removed remote entity, instead exposed 2 additional services
  - `mydolphin_plus.drive` - Manually drive the robot
  - `mydolphin_plus.pickup` - Pickup
- Loading correct data for:
  - Binary Sensors: Status, Connection, Filter Bag Status, Delayed Schedule, Daily Schedule (Per day)
  - Select: Cleaning Mode, Led Mode
  - Sensor: Cleaning Time, Cleaning Time Left
  - Switch: Power, Led Enabled

## v0.0.2

- Create stub functions in MyDolphinPlusAPI and its proxy methods in MyDolphinPlusHomeAssistantManager
- Add HA components (More details in [README](README.md))
  - Binary Sensors: Status, Filter Bag Status, Delayed Schedule, Daily Schedule (Per day)
  - Remote
  - Select: Cleaning Mode, Led Mode
  - Sensor: Connection Type, Cleaning Time, Cleaning Time Left
  - Switch: Power, Led Enabled

## v0.0.1

Initial changes - functionality changes, refactor and restructuring of based code to match needs for HA custom component

Functionality:

- Add additional API call to retrieve robot details from `api/serialnumbers/getrobotdetailsbymusn`
- Subscribe to following MQTT topic to get all details from device
  - $aws/things/{}/shadow/get/#
  - $aws/things/{}/shadow/update/#
  - Maytronics/{}/main

Refactor / Restructure:

- Add boilerplate of HA custom component (based on Shinobi Video NVR)
- Add pre-commit
- Switch HTTP requests to async by changing all `requests` to `aiohttp`
- Cleanup string builders to more efficient approach
- Move constants to const file
- Move certificate `AmazonRootCA.pem` to API directory
- Use `logging` component for logging to console instead of `print`
- Update test file to call `MyDolphinPlusAPI` that will be used by HA
- Add testing environment variables

| Environment Variable | Type    | Default | Description                                                                                                               |
| -------------------- | ------- | ------- | ------------------------------------------------------------------------------------------------------------------------- |
| TEST_USERNANE        | String  | -       | Username used for MyDolphin Plus                                                                                          |
| TEST_PASSWORD        | String  | -       | Password used for MyDolphin Plus                                                                                          |
| DEBUG                | Boolean | False   | Setting to True will present DEBUG log level message while testing the code, False will set the minimum log level to INFO |

TODO:

- Create sensors and binary sensors based on data retrieved from the MyDolphin Plus app and cloud
- Test the solution within HA
- Add custom component to HACS
- Update [README.md](README.md) (currently available in [info.md](info.md))
