namespace ftp2m3u

open Avalonia
open Avalonia.Controls.ApplicationLifetimes
open Avalonia.Input
open Avalonia.Themes.Fluent
open Avalonia.FuncUI.Hosts
open Avalonia.Styling
open FFMpegCore
open FFMpegCore.Extensions.Downloader
open System

type MainWindow() as this =
  inherit HostWindow()

  do
    base.Title <- "ftp2m3u"
    base.Width <- 1600.0
    base.Height <- 600.0
    this.Content <- Ftp2m3u.view


type App() =
  inherit Application()

  override this.Initialize() =
    this.Styles.Add(FluentTheme())
    this.RequestedThemeVariant <- ThemeVariant.Light

  override this.OnFrameworkInitializationCompleted() =
    match this.ApplicationLifetime with
    | :? IClassicDesktopStyleApplicationLifetime as desktopLifetime -> desktopLifetime.MainWindow <- MainWindow()
    | _ -> ()

module Program =

  [<EntryPoint>]
  let main (args: string[]) =
    GlobalFFOptions.Configure(fun options -> options.BinaryFolder <- "./ffmpeg-bins")

    if not (IO.File.Exists "./ffmpeg-bins/ffprobe.exe") then
      FFMpegDownloader.DownloadBinariesAsync().GetAwaiter().GetResult() |> ignore

    AppBuilder.Configure<App>().UsePlatformDetect().UseSkia().StartWithClassicDesktopLifetime(args)