[DefaultOutputDestinationSettings = [DestinationDefinition = [Kind = "Reference", QueryName = "DefaultDestination", IsNewTarget = true], UpdateMethod = [Kind = "Replace"], DestinationTypeSettings = [Kind = "Table"]], StagingDefinition = [Kind = "FastCopy"]]

section Section1;

shared DefaultDestination = Lakehouse.Contents([EnableFolding = false]){[workspaceId = "a909d72c-b4bd-4397-beec-c93281c799b2"]}[Data]{[lakehouseId = "8e760719-e147-40c8-b51f-a5729ee75f4c"]}[Data];

[DataDestinations = {[Definition = [Kind = "Reference", QueryName = "T_F41SCHEDULE_B43 csv_DataDestination", IsNewTarget = true], Settings = [Kind = "Manual", AllowCreation = true, ColumnSettings = [Mappings = {[SourceColumnName = "As of Year", DestinationColumnName = "As of Year"], [SourceColumnName = "Carrier Code", DestinationColumnName = "Carrier Code"], [SourceColumnName = "Carrier Name", DestinationColumnName = "Carrier Name"], [SourceColumnName = "Manufacture Year", DestinationColumnName = "Manufacture Year"], [SourceColumnName = "Unique Carrier Name", DestinationColumnName = "Unique Carrier Name"], [SourceColumnName = "Serial Number", DestinationColumnName = "Serial Number"], [SourceColumnName = "Tail Number", DestinationColumnName = "Tail Number"], [SourceColumnName = "Aircraft Status", DestinationColumnName = "Aircraft Status"], [SourceColumnName = "Operation Status", DestinationColumnName = "Operation Status"], [SourceColumnName = "Number of Seats", DestinationColumnName = "Number of Seats"], [SourceColumnName = "Manufacturer", DestinationColumnName = "Manufacturer"], [SourceColumnName = "Aircraft Type", DestinationColumnName = "Aircraft Type"], [SourceColumnName = "Model", DestinationColumnName = "Model"], [SourceColumnName = "Capacity in Pounds", DestinationColumnName = "Capacity in Pounds"], [SourceColumnName = "Acquisition Date", DestinationColumnName = "Acquisition Date"], [SourceColumnName = "AirlineID", DestinationColumnName = "AirlineID"], [SourceColumnName = "Unique Carrier Code", DestinationColumnName = "Unique Carrier Code"]}], DynamicSchema = false, UpdateMethod = [Kind = "Replace"], TypeSettings = [Kind = "Table"]]]}]
shared #"T_F41SCHEDULE_B43 csv" = let
  Source = Lakehouse.Contents(null),
  Navigation = Source{[workspaceId = "a909d72c-b4bd-4397-beec-c93281c799b2"]}[Data],
  #"Navigation 1" = Navigation{[lakehouseId = "8e760719-e147-40c8-b51f-a5729ee75f4c"]}[Data],
  #"Navigation 2" = #"Navigation 1"{[Id = "Files", ItemKind = "Folder"]}[Data],
  #"Navigation 3" = #"Navigation 2"{[Name = "Aircraft"]}[Content],
  #"Navigation 4" = #"Navigation 3"{[Name = "T_F41SCHEDULE_B43.csv"]}[Content],
  #"Imported CSV" = Csv.Document(#"Navigation 4", [Delimiter = ",", Columns = 17, Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
  #"Promoted headers" = Table.PromoteHeaders(#"Imported CSV", [PromoteAllScalars = true]),
  #"Changed column type" = Table.TransformColumnTypes(#"Promoted headers", {{"YEAR", Int64.Type}, {"CARRIER", type text}, {"CARRIER_NAME", type text}, {"MANUFACTURE_YEAR", Int64.Type}, {"UNIQUE_CARRIER_NAME", type text}, {"SERIAL_NUMBER", type text}, {"TAIL_NUMBER", type text}, {"AIRCRAFT_STATUS", type text}, {"OPERATING_STATUS", type text}, {"NUMBER_OF_SEATS", Int64.Type}, {"MANUFACTURER", type text}, {"AIRCRAFT_TYPE", Int64.Type}, {"MODEL", type text}, {"CAPACITY_IN_POUNDS", Int64.Type}, {"ACQUISITION_DATE", type datetime}, {"AIRLINE_ID", Int64.Type}, {"UNIQUE_CARRIER", type text}}),
  #"Renamed columns" = Table.RenameColumns(#"Changed column type", {{"YEAR", "As of Year"}, {"CARRIER", "Carrier Code"}, {"CARRIER_NAME", "Carrier Name"}, {"MANUFACTURE_YEAR", "Manufacture Year"}, {"UNIQUE_CARRIER_NAME", "Unique Carrier Name"}, {"SERIAL_NUMBER", "Serial Number"}, {"TAIL_NUMBER", "Tail Number"}, {"AIRCRAFT_STATUS", "Aircraft Status"}, {"OPERATING_STATUS", "Operation Status"}, {"NUMBER_OF_SEATS", "Number of Seats"}, {"MANUFACTURER", "Manufacturer"}, {"AIRCRAFT_TYPE", "Aircraft Type"}, {"MODEL", "Model"}, {"CAPACITY_IN_POUNDS", "Capacity in Pounds"}, {"ACQUISITION_DATE", "Acquisition Date"}, {"AIRLINE_ID", "AirlineID"}, {"UNIQUE_CARRIER", "Unique Carrier Code"}}),
  #"Changed column type 1" = Table.TransformColumnTypes(#"Renamed columns", {{"Acquisition Date", type date}})
in
  #"Changed column type 1";
shared #"T_F41SCHEDULE_B43 csv_DataDestination" = let
  Pattern = Lakehouse.Contents([CreateNavigationProperties = false, EnableFolding = false]),
  Navigation_1 = Pattern{[workspaceId = "a909d72c-b4bd-4397-beec-c93281c799b2"]}[Data],
  Navigation_2 = Navigation_1{[lakehouseId = "8e760719-e147-40c8-b51f-a5729ee75f4c"]}[Data],
  TableNavigation = Navigation_2{[Id = "aircraft", ItemKind = "Table"]}?[Data]?
in
  TableNavigation;
