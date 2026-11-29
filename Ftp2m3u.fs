namespace ftp2m3u

module Ftp2m3u =
  open Avalonia.Controls
  open Avalonia.FuncUI
  open Avalonia.FuncUI.DSL
  open Avalonia.Layout
  open Avalonia.Media
  open Avalonia.Controls.Primitives
  open MsBox.Avalonia
  open MsBox.Avalonia.Enums
  open FluentFTP
  open FluentFTP.Helpers
  open System.IO
  open Avalonia.Platform.Storage
  open Avalonia.Interactivity
  open System.Net

  [<RequireQualifiedAccess>]
  type PathType =
    | Directory
    | File

  type Path =
    {
      EntryPath: string
      EntryType: PathType
    }

    override this.ToString() =
      match this.EntryType with
      | PathType.Directory -> "📁 " + this.EntryPath
      | PathType.File -> "📄 " + this.EntryPath

  let append_new_item selectedItem rightListBoxItems =
    match selectedItem with
    | Some item -> rightListBoxItems @ [ item ]
    | None -> rightListBoxItems

  let remove_item_at rhsSelectedItemIdx rightListBoxItems =
    if rhsSelectedItemIdx >= 0 then
      List.removeAt rhsSelectedItemIdx rightListBoxItems
    else
      rightListBoxItems


  let connectFtp host port user password =
    try
      let client = new FtpClient(host = host, port = port, user = user, pass = password)
      client.Connect() |> ignore
      Some client
    with ex ->
      None // Add proper error message for the end user

  let fileToM3uPath host port username password path =
    let stripped_path =
      if path.EntryPath.StartsWith("/") then
        path.EntryPath.Substring(1)
      else
        path.EntryPath in

    let encoded_path = WebUtility.UrlEncode(stripped_path) in

    "ftp://"
    + username
    + ":"
    + password
    + host
    + port.ToString()
    + "/"
    + encoded_path

  let getFileName (path: string) = path.Split('/') |> Array.last

  let rec listBoxToM3uInner rightListboxItems pathToFtp m3uFileContent =
    match m3uFileContent with
    | "" -> listBoxToM3uInner rightListboxItems pathToFtp "#EXTM3U\n"
    | _ ->
      match rightListboxItems with
      | head :: tail ->
        m3uFileContent
        + "#EXTINF:-1,"
        + getFileName head.EntryPath
        + "\n"
        + pathToFtp head
        + "\n"
        |> listBoxToM3uInner tail pathToFtp
      | [] -> m3uFileContent

  let ftpItemToPath (item: FtpListItem) =
    match item.Type with
    | FtpObjectType.Directory ->
      {
        EntryPath = item.FullName
        EntryType = PathType.Directory
      }
    | _ ->
      {
        EntryPath = item.FullName
        EntryType = PathType.File
      }

  let listFtpDir (ftpClient: FtpClient option) (dir: Path) =
    match ftpClient with
    | Some client -> client.GetListing(dir.EntryPath) |> Array.map ftpItemToPath |> Array.toList
    | None -> []

  let isDir (path: Path option) =
    match path with
    | Some { EntryType = PathType.Directory } -> true
    | _ -> false

  let parenDir (path: Path) =
    {
      EntryPath = path.EntryPath.GetFtpDirectoryName()
      EntryType = PathType.Directory
    }

  let view =
    Component(fun ctx ->
      let selectedItem = ctx.useState<Path option> None
      let rightListBoxItems = ctx.useState<Path list> []
      let leftHandSideList = ctx.useState<Path list> []
      let rhsSelectedItemIdx = ctx.useState<int> -1
      let ftpHost = ctx.useState<string> ""
      let ftpPort = ctx.useState<string> ""
      let ftpUser = ctx.useState<string> ""
      let ftpPassword = ctx.useState<string> ""
      let ftpClient = ctx.useState<FtpClient option> None

      let currentDir =
        ctx.useState<Path>
          {
            EntryPath = "/"
            EntryType = PathType.Directory
          }


      let addAction _ =
        append_new_item selectedItem.Current rightListBoxItems.Current
        |> rightListBoxItems.Set

      let doubleTapAction _ =
        if isDir selectedItem.Current then
          match selectedItem.Current with
          | Some dirpath ->
            currentDir.Set dirpath

            dirpath |> listFtpDir ftpClient.Current |> leftHandSideList.Set
          | None -> ()
        else
          addAction ()

      let rightTapAction _ =
        currentDir.Current |> parenDir |> currentDir.Set
        currentDir.Current |> listFtpDir ftpClient.Current |> leftHandSideList.Set

      let createPlaylistAction (e: RoutedEventArgs) =
        match ftpClient.Current with
        | None -> ()
        | Some client ->
          task {
            let topLevel = TopLevel.GetTopLevel(e.Source :?> Control)

            let content =
              listBoxToM3uInner
                rightListBoxItems.Current
                (fileToM3uPath ftpHost.Current ftpPort.Current ftpUser.Current ftpPassword.Current)
                ""

            let options =
              FilePickerSaveOptions(
                Title = "Save Playlist",
                SuggestedFileName = "playlist.m3u",
                DefaultExtension = "m3u",
                FileTypeChoices = [| FilePickerFileType("M3U Playlist", Patterns = [| "*.m3u" |]) |]
              )

            let! file = topLevel.StorageProvider.SaveFilePickerAsync(options)

            if not (isNull file) then
              use! stream = file.OpenWriteAsync()
              stream.SetLength(0L)
              use writer = new StreamWriter(stream)
              do! writer.WriteAsync(content)
          }
          |> ignore


      Grid.create
        [
          Grid.rowDefinitions "Auto, Auto, *"
          Grid.rowSpacing 5
          Grid.children
            [

              // Connection header
              StackPanel.create
                [
                  Grid.row 0
                  StackPanel.orientation Orientation.Horizontal
                  StackPanel.horizontalAlignment HorizontalAlignment.Center
                  StackPanel.spacing 10.0
                  StackPanel.margin 10.0
                  StackPanel.children
                    [

                      TextBox.create
                        [
                          TextBox.placeHolderText "Host"
                          TextBox.width 500.0
                          TextBox.onTextChanged (fun text -> ftpHost.Set text)
                        ]

                      TextBox.create
                        [
                          TextBox.placeHolderText "Port"
                          TextBox.width 70.0
                          TextBox.onTextChanged (fun text -> ftpPort.Set text)
                        ]

                      TextBox.create
                        [
                          TextBox.placeHolderText "User"
                          TextBox.width 120.0
                          TextBox.onTextChanged (fun text -> ftpUser.Set text)
                        ]

                      TextBox.create
                        [
                          TextBox.placeHolderText "Password"
                          TextBox.passwordChar '●'
                          TextBox.width 120.0
                          TextBox.onTextChanged (fun text -> ftpPassword.Set text)
                        ]

                      Button.create
                        [
                          Button.content "Connect"
                          Button.verticalAlignment VerticalAlignment.Center
                          Button.onClick (fun _ ->
                            match System.Int32.TryParse ftpPort.Current with
                            | true, parsedPort ->
                              connectFtp ftpHost.Current parsedPort ftpUser.Current ftpPassword.Current
                              |> ftpClient.Set

                              currentDir.Current |> listFtpDir ftpClient.Current |> leftHandSideList.Set
                            | _ ->
                              let box =
                                MessageBoxManager.GetMessageBoxStandard(
                                  "Error",
                                  "Invalid port number!",
                                  ButtonEnum.Ok,
                                  Icon.Error
                                )

                              box.ShowAsync() |> ignore)
                        ]
                    ]
                ]
              // Current dir shower
              Grid.create
                [
                  Grid.row 1
                  Grid.columnDefinitions "6*, *"
                  Grid.columnSpacing 10.0
                  Grid.horizontalAlignment HorizontalAlignment.Stretch
                  Grid.children
                    [
                      TextBox.create
                        [
                          Grid.column 0
                          TextBox.text (currentDir.Current.ToString())
                          TextBox.isReadOnly true
                          TextBox.horizontalAlignment HorizontalAlignment.Stretch
                        ]
                      Button.create
                        [
                          Grid.column 1
                          Button.content "Up one dir"
                          Button.onClick rightTapAction
                          Button.horizontalAlignment HorizontalAlignment.Stretch
                          Button.horizontalContentAlignment HorizontalAlignment.Center
                          Button.verticalAlignment VerticalAlignment.Center
                        ]
                    ]
                ]
              // Main content
              Grid.create
                [
                  Grid.row 2
                  Grid.columnDefinitions "*,Auto,*"
                  Grid.children
                    [
                      ListBox.create
                        [
                          Grid.column 0
                          ListBox.background Brushes.Transparent
                          ListBox.horizontalScrollBarVisibility ScrollBarVisibility.Auto
                          ListBox.verticalScrollBarVisibility ScrollBarVisibility.Auto
                          ListBox.dataItems leftHandSideList.Current
                          ListBox.onSelectedItemChanged (fun (item: obj) ->
                            match item with
                            | :? Path as path -> Some path
                            | _ -> None
                            |> selectedItem.Set)
                          ListBox.onDoubleTapped doubleTapAction
                          ListBox.onPointerPressed (fun e ->
                            let point = e.GetCurrentPoint(null)

                            if point.Properties.IsRightButtonPressed then
                              rightTapAction ())
                        ]

                      StackPanel.create
                        [
                          Grid.column 1
                          StackPanel.orientation Orientation.Vertical
                          StackPanel.verticalAlignment VerticalAlignment.Top
                          StackPanel.horizontalAlignment HorizontalAlignment.Center
                          StackPanel.spacing 5.0
                          StackPanel.children
                            [
                              Button.create
                                [
                                  Button.content "Add >>"
                                  Button.horizontalContentAlignment HorizontalAlignment.Center
                                  Button.verticalContentAlignment VerticalAlignment.Center
                                  Button.width 200.0
                                  Button.onClick doubleTapAction
                                ]
                              Button.create
                                [
                                  Button.content "<< Remove"
                                  Button.horizontalContentAlignment HorizontalAlignment.Center
                                  Button.verticalContentAlignment VerticalAlignment.Center
                                  Button.width 200.0
                                  Button.onClick (fun _ ->
                                    remove_item_at rhsSelectedItemIdx.Current rightListBoxItems.Current
                                    |> rightListBoxItems.Set)
                                ]
                              Button.create
                                [
                                  Button.content "Create Playlist"
                                  Button.horizontalContentAlignment HorizontalAlignment.Center
                                  Button.verticalContentAlignment VerticalAlignment.Center
                                  Button.width 200.0
                                  Button.onClick createPlaylistAction
                                ]
                            ]
                        ]

                      ListBox.create
                        [
                          Grid.column 2
                          ListBox.background Brushes.Transparent
                          ListBox.horizontalScrollBarVisibility ScrollBarVisibility.Auto
                          ListBox.verticalScrollBarVisibility ScrollBarVisibility.Auto
                          ListBox.dataItems rightListBoxItems.Current
                          ListBox.onSelectedIndexChanged (fun item_idx -> item_idx |> rhsSelectedItemIdx.Set)
                        ]
                    ]
                ]
            ]
        ])