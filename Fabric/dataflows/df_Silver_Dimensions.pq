[DefaultOutputDestinationSettings = [DestinationDefinition = [Kind = "Reference", QueryName = "DefaultDestination", IsNewTarget = true], UpdateMethod = [Kind = "Replace"], DestinationTypeSettings = [Kind = "Table"]], StagingDefinition = [Kind = "FastCopy"]]
section Section1;
shared DefaultDestination = Lakehouse.Contents([EnableFolding = false]){[workspaceId = "a909d72c-b4bd-4397-beec-c93281c799b2"]}[Data]{[lakehouseId = "fbe5e34a-cf62-40ac-bb3b-8e575782d516"]}[Data];
[DataDestinations = {[Definition = [Kind = "Reference", QueryName = "airports_DataDestination", IsNewTarget = true], Settings = [Kind = "Manual", AllowCreation = true, ColumnSettings = [Mappings = {[SourceColumnName = "airport_code", DestinationColumnName = "airport_code"], [SourceColumnName = "airport_name", DestinationColumnName = "airport_name"], [SourceColumnName = "city", DestinationColumnName = "city"], [SourceColumnName = "state", DestinationColumnName = "state"], [SourceColumnName = "latitude", DestinationColumnName = "latitude"], [SourceColumnName = "longitude", DestinationColumnName = "longitude"], [SourceColumnName = "hub_size", DestinationColumnName = "hub_size"], [SourceColumnName = "metro_area", DestinationColumnName = "metro_area"]}], DynamicSchema = false, UpdateMethod = [Kind = "Replace"], TypeSettings = [Kind = "Table"]]]}]
shared airports = let
  Source = Lakehouse.Contents(null),
  Workspace = Source{[workspaceId = "a909d72c-b4bd-4397-beec-c93281c799b2"]}[Data],
  Bronze = Workspace{[lakehouseId = "8e760719-e147-40c8-b51f-a5729ee75f4c"]}[Data],
  BronzeFiles = Bronze{[Id = "Files", ItemKind = "Folder"]}[Data],
  CsvFile = BronzeFiles{[Name = "Dimensions"]}[Content]{[Name = "Airports.csv"]}[Content],
  BronzeTable = Table.PromoteHeaders(Csv.Document(CsvFile, [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]), [PromoteAllScalars = true]),
  #"Kept Columns" = Table.SelectColumns(BronzeTable, {"Airport Code", "Airport", "City", "State", "Latitude", "Longitude", "Hub Size", "Metro Area"}),
  #"Renamed to Standard" = Table.RenameColumns(#"Kept Columns", {{"Airport Code", "airport_code"}, {"Airport", "airport_name"}, {"City", "city"}, {"State", "state"}, {"Latitude", "latitude"}, {"Longitude", "longitude"}, {"Hub Size", "hub_size"}, {"Metro Area", "metro_area"}}),
  #"Set Types" = Table.TransformColumnTypes(#"Renamed to Standard", {{"airport_code", type text}, {"airport_name", type text}, {"city", type text}, {"state", type text}, {"latitude", type number}, {"longitude", type number}, {"hub_size", type text}, {"metro_area", type text}}),
  Result = #"Set Types"
in
  Result;
shared airports_DataDestination = let
  Pattern = Lakehouse.Contents([CreateNavigationProperties = false, EnableFolding = false]),
  Navigation_1 = Pattern{[workspaceId = "a909d72c-b4bd-4397-beec-c93281c799b2"]}[Data],
  Navigation_2 = Navigation_1{[lakehouseId = "fbe5e34a-cf62-40ac-bb3b-8e575782d516"]}[Data],
  TableNavigation = Navigation_2{[Id = "airports", ItemKind = "Table"]}?[Data]?
in
  TableNavigation;
[DataDestinations = {[Definition = [Kind = "Reference", QueryName = "carriers_DataDestination", IsNewTarget = true], Settings = [Kind = "Manual", AllowCreation = true, ColumnSettings = [Mappings = {[SourceColumnName = "carrier_code", DestinationColumnName = "carrier_code"], [SourceColumnName = "carrier_name", DestinationColumnName = "carrier_name"]}], DynamicSchema = false, UpdateMethod = [Kind = "Replace"], TypeSettings = [Kind = "Table"]]]}]
shared carriers = let
  Source = Lakehouse.Contents(null),
  Workspace = Source{[workspaceId = "a909d72c-b4bd-4397-beec-c93281c799b2"]}[Data],
  Bronze = Workspace{[lakehouseId = "8e760719-e147-40c8-b51f-a5729ee75f4c"]}[Data],
  BronzeFiles = Bronze{[Id = "Files", ItemKind = "Folder"]}[Data],
  CsvFile = BronzeFiles{[Name = "Dimensions"]}[Content]{[Name = "Carriers.csv"]}[Content],
  BronzeTable = Table.PromoteHeaders(Csv.Document(CsvFile, [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]), [PromoteAllScalars = true]),
  #"Kept Columns" = Table.SelectColumns(BronzeTable, {"Carrier Code", "Carrier Name"}),
  #"Renamed to Standard" = Table.RenameColumns(#"Kept Columns", {{"Carrier Code", "carrier_code"}, {"Carrier Name", "carrier_name"}}),
  #"Set Types" = Table.TransformColumnTypes(#"Renamed to Standard", {{"carrier_code", type text}, {"carrier_name", type text}}),
  Result = #"Set Types"
in
  Result;
shared carriers_DataDestination = let
  Pattern = Lakehouse.Contents([CreateNavigationProperties = false, EnableFolding = false]),
  Navigation_1 = Pattern{[workspaceId = "a909d72c-b4bd-4397-beec-c93281c799b2"]}[Data],
  Navigation_2 = Navigation_1{[lakehouseId = "fbe5e34a-cf62-40ac-bb3b-8e575782d516"]}[Data],
  TableNavigation = Navigation_2{[Id = "carriers", ItemKind = "Table"]}?[Data]?
in
  TableNavigation;
[DataDestinations = {[Definition = [Kind = "Reference", QueryName = "cancellation_reasons_DataDestination", IsNewTarget = true], Settings = [Kind = "Manual", AllowCreation = true, ColumnSettings = [Mappings = {[SourceColumnName = "cancellation_code", DestinationColumnName = "cancellation_code"], [SourceColumnName = "cancellation_reason", DestinationColumnName = "cancellation_reason"]}], DynamicSchema = false, UpdateMethod = [Kind = "Replace"], TypeSettings = [Kind = "Table"]]]}]
shared cancellation_reasons = let
  Source = Lakehouse.Contents(null),
  Workspace = Source{[workspaceId = "a909d72c-b4bd-4397-beec-c93281c799b2"]}[Data],
  Bronze = Workspace{[lakehouseId = "8e760719-e147-40c8-b51f-a5729ee75f4c"]}[Data],
  BronzeFiles = Bronze{[Id = "Files", ItemKind = "Folder"]}[Data],
  CsvFile = BronzeFiles{[Name = "Dimensions"]}[Content]{[Name = "CancellationCodes.csv"]}[Content],
  BronzeTable = Table.PromoteHeaders(Csv.Document(CsvFile, [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]), [PromoteAllScalars = true]),
  #"Kept Columns" = Table.SelectColumns(BronzeTable, {"Cancellation Code", "Cancellation Reason"}),
  #"Renamed to Standard" = Table.RenameColumns(#"Kept Columns", {{"Cancellation Code", "cancellation_code"}, {"Cancellation Reason", "cancellation_reason"}}),
  #"Set Types" = Table.TransformColumnTypes(#"Renamed to Standard", {{"cancellation_code", type text}, {"cancellation_reason", type text}}),
  Result = #"Set Types"
in
  Result;
shared cancellation_reasons_DataDestination = let
  Pattern = Lakehouse.Contents([CreateNavigationProperties = false, EnableFolding = false]),
  Navigation_1 = Pattern{[workspaceId = "a909d72c-b4bd-4397-beec-c93281c799b2"]}[Data],
  Navigation_2 = Navigation_1{[lakehouseId = "fbe5e34a-cf62-40ac-bb3b-8e575782d516"]}[Data],
  TableNavigation = Navigation_2{[Id = "cancellation_reasons", ItemKind = "Table"]}?[Data]?
in
  TableNavigation;
[DataDestinations = {[Definition = [Kind = "Reference", QueryName = "aircraft_DataDestination", IsNewTarget = true], Settings = [Kind = "Manual", AllowCreation = true, ColumnSettings = [Mappings = {[SourceColumnName = "as_of_year", DestinationColumnName = "as_of_year"], [SourceColumnName = "carrier_code", DestinationColumnName = "carrier_code"], [SourceColumnName = "carrier_name", DestinationColumnName = "carrier_name"], [SourceColumnName = "manufacture_year", DestinationColumnName = "manufacture_year"], [SourceColumnName = "unique_carrier_name", DestinationColumnName = "unique_carrier_name"], [SourceColumnName = "serial_number", DestinationColumnName = "serial_number"], [SourceColumnName = "tail_number", DestinationColumnName = "tail_number"], [SourceColumnName = "aircraft_status", DestinationColumnName = "aircraft_status"], [SourceColumnName = "operation_status", DestinationColumnName = "operation_status"], [SourceColumnName = "number_of_seats", DestinationColumnName = "number_of_seats"], [SourceColumnName = "manufacturer", DestinationColumnName = "manufacturer"], [SourceColumnName = "aircraft_type", DestinationColumnName = "aircraft_type"], [SourceColumnName = "model", DestinationColumnName = "model"], [SourceColumnName = "capacity_lbs", DestinationColumnName = "capacity_lbs"], [SourceColumnName = "acquisition_date", DestinationColumnName = "acquisition_date"], [SourceColumnName = "airline_id", DestinationColumnName = "airline_id"], [SourceColumnName = "unique_carrier_code", DestinationColumnName = "unique_carrier_code"]}], DynamicSchema = false, UpdateMethod = [Kind = "Replace"], TypeSettings = [Kind = "Table"]]]}]
shared aircraft = let
  Source = Lakehouse.Contents(null),
  Workspace = Source{[workspaceId = "a909d72c-b4bd-4397-beec-c93281c799b2"]}[Data],
  Bronze = Workspace{[lakehouseId = "8e760719-e147-40c8-b51f-a5729ee75f4c"]}[Data],
  BronzeTable = Bronze{[Name = "aircraft", ItemKind = "Table"]}[Data],
  #"Kept Columns" = Table.SelectColumns(BronzeTable, {"As of Year", "Carrier Code", "Carrier Name", "Manufacture Year", "Unique Carrier Name", "Serial Number", "Tail Number", "Aircraft Status", "Operation Status", "Number of Seats", "Manufacturer", "Aircraft Type", "Model", "Capacity in Pounds", "Acquisition Date", "AirlineID", "Unique Carrier Code"}),
  #"Renamed to Standard" = Table.RenameColumns(#"Kept Columns", {{"As of Year", "as_of_year"}, {"Carrier Code", "carrier_code"}, {"Carrier Name", "carrier_name"}, {"Manufacture Year", "manufacture_year"}, {"Unique Carrier Name", "unique_carrier_name"}, {"Serial Number", "serial_number"}, {"Tail Number", "tail_number"}, {"Aircraft Status", "aircraft_status"}, {"Operation Status", "operation_status"}, {"Number of Seats", "number_of_seats"}, {"Manufacturer", "manufacturer"}, {"Aircraft Type", "aircraft_type"}, {"Model", "model"}, {"Capacity in Pounds", "capacity_lbs"}, {"Acquisition Date", "acquisition_date"}, {"AirlineID", "airline_id"}, {"Unique Carrier Code", "unique_carrier_code"}}),
  #"Set Types" = Table.TransformColumnTypes(#"Renamed to Standard", {{"as_of_year", Int64.Type}, {"carrier_code", type text}, {"carrier_name", type text}, {"manufacture_year", Int64.Type}, {"unique_carrier_name", type text}, {"serial_number", type text}, {"tail_number", type text}, {"aircraft_status", type text}, {"operation_status", type text}, {"number_of_seats", Int64.Type}, {"manufacturer", type text}, {"aircraft_type", Int64.Type}, {"model", type text}, {"capacity_lbs", Int64.Type}, {"acquisition_date", type date}, {"airline_id", Int64.Type}, {"unique_carrier_code", type text}}),
  #"Sorted latest first" = Table.Buffer(Table.Sort(#"Set Types", {{"as_of_year", Order.Descending}, {"acquisition_date", Order.Descending}})),
  #"Unique tail numbers" = Table.Distinct(Table.SelectRows(#"Sorted latest first", each [tail_number] <> null and [tail_number] <> ""), {"tail_number"}),
  Result = #"Unique tail numbers"
in
  Result;
shared aircraft_DataDestination = let
  Pattern = Lakehouse.Contents([CreateNavigationProperties = false, EnableFolding = false]),
  Navigation_1 = Pattern{[workspaceId = "a909d72c-b4bd-4397-beec-c93281c799b2"]}[Data],
  Navigation_2 = Navigation_1{[lakehouseId = "fbe5e34a-cf62-40ac-bb3b-8e575782d516"]}[Data],
  TableNavigation = Navigation_2{[Id = "aircraft", ItemKind = "Table"]}?[Data]?
in
  TableNavigation;
