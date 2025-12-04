define(['marionette',
        'models/module',
        'utils',
        'jquery',
        'jquery.flot',
        'jquery.flot.resize',
        'jquery.flot.selection',
        'jquery.flot.downsample',
        'jquery.flot.axislabels',
], function(Marionette, Module, utils, $) {
       

  return Marionette.ItemView.extend({
      template: _.template('<figure></figure><figcaption><input type="text" class="y_start" value="0" /><input type="text" class="y_end" value="1" /> <input type="text" class="t" value="0" /> <span class="cursor"></span> <span class="counts"></span></figcaption>'),

      events: {
          'plothover': 'cursor',
          'plotselected': 'zoom',
          'dblclick canvas': 'reset',

          'change @ui.y_st': 'updateModules',
          'change @ui.y_en': 'updateModules',
          'change @ui.t': 'updateModules',
      },

      ui: {
          y_st: '.y_start',
          y_en: '.y_end',
          t: '.t',
          cur: '.cursor',
          cts: '.counts',
      },

      cursor: function(e, pos, item) {
          if (!item) return
          this.ui.cur.html('x: '+item.datapoint[0].toFixed(1) + ' y: '+item.datapoint[1].toFixed(1))
      },


      toggleT: function()  {
          // if (this.module.get('mod_type') == '3D') this.ui.t.show()
          if (this.modules.at(0).get('mod_type') == '3D') this.ui.t.show()
          else this.ui.t.hide()
      },


      getStartY: function() {
          return this.ui.y_st.val()
      },

      getEndY: function() {
          return this.ui.y_en.val()
      },

      getT: function() {
          return this.ui.t.val()
      },

      // updateModule: function() {
      //     this.module.doFetch({ success: this.toggleT.bind(this) })
      // },

      updateModules: function() {
        console.log('update modules')
          var ready = []
          this.modules.each(function(m) {
              m.queryParams.start_y = this.getStartY.bind(this)
              m.queryParams.end_y = this.getEndY.bind(this)
              m.queryParams.t = this.getT.bind(this)
              ready.push(m.doFetch())
          }, this)

          $.when.apply($, ready).done(this.dataChanged.bind(this))
      },

                                    
      initialize: function(options) {
          this.watch = true

          this.modules = options.modules
          this.listenTo(this.modules, 'reset', this.updateModules)
          this.listenTo(app,'advance:mode', this.setHeight, this)

          // this.module = options.module

          // this.module.queryParams.start_y = this.getStartY.bind(this)
          // this.module.queryParams.end_y = this.getEndY.bind(this)
          // this.module.queryParams.t = this.getT.bind(this)

          // this.listenTo(this.module, 'sync', this.dataChanged)

      },


      dataChanged: function(e) {
          console.log('data changed', this.watch)
          this.toggleT()
          if (this.watch) {
              this.draw()
          }
      },

      setWatch: function(options) {
          this.watch = options.value
          if (options.refresh) this.draw()
      },
      
      
      setHeight: function() {
          this.$el.find('figure').height(this.$el.closest('section').height()-60)
      },

      onShow: function() {
          console.log('rendering')
          this.setHeight()
          this.draw()
      },


      reset: function(e) {

          this.zoom(e, {
            xaxis: {
              from: null, to: null
            },
            yaxis: {
              from: null, to: null
            },
          })
      },

      zoom: function(e, ranges) {
          var opts = this.plot.getOptions()
          opts.xaxes[0].min = ranges.xaxis.from
          opts.xaxes[0].max = ranges.xaxis.to
          opts.yaxes[0].min = ranges.yaxis.from
          opts.yaxes[0].max = ranges.yaxis.to

          // app.status({ message: '<i class="fa fa-cog fa-spin"></i> Plotting' })

          if (ranges.xaxis.from != null && ranges.xaxis.to != null) {
              var data = []
              _.each(this._data, function(d, i) {
                  var s = {}
                  s.label = d.label
                  s.data = d.data.slice(ranges.xaxis.from, ranges.xaxis.to)
                  s.yaxis = d.yaxis

                  data.push(s)
              })
          } else var data = this._data

          this.plot.setData(data)

          this.plot.setupGrid()
          this.plot.draw()
          this.plot.clearSelection()
          // app.status({ message: 'Plotted', timeout: 3000 })
      },

      draw: function() {
          console.log('plotting')

          var x,y
          var first = this.modules.at(0)
          if (first) {
              x = first.get('x_label')
              y = first.get('z_label')
          }

          var options = {
              grid: {
                  borderWidth: 0,
                  hoverable: true,
                  clickable: true
              },
              xaxis: {
                  minTickSize: 1,
                  tickDecimals: 0,
              },
              selection: { mode: 'xy' },
              lines: {
                lineWidth: 1,
              },
              series: {
                  downsample: {
                      threshold: 2000
                  }
              },
              axisLabels: {
                  show: true
              },
              xaxes: [{
                  axisLabel: x,
              }],
              yaxes: [{
                  axisLabel: y,
              }, { show: false }],

              legend: {
                  backgroundOpacity: 1
                  // container: this.$el.find('figcaption')
              },

              hooks: {
                  // draw: [function() {app.status({ message: 'Plotted', timeout: 3000 })}],
                  drawSeries: [function(plot, ctx, series, i, len) {app.status({ message: '<i class="fa fa-cog fa-spin"></i> Drawing Series '+i+'/'+len, timeout: 2000 })}],
              },
          }

          var d = []

          cts = false
          this.modules.each(function(m) {
              var details = m.get('details')
              _.each(m.get('data'), function(s,i) {
                  var series = []
                  _.each(s, function(v,j) {
                      series.push([j,v])
                  }, this)

                  var sd = details && i < details.labels.length ? details.labels[i] : null
                  var lab = m.get('title') + ': ' + (sd ? sd.name : m.get('y_label')+i)
                  var yax = sd ? (sd.yaxis ? sd.yaxis : 1) : 1
                  d.push({ label: lab, data: series, yaxis: yax })
              }, this)

              if (/xsp3_sys\d+_chan\d+/.test(m.get('module'))) cts = m.get('sum')
          }, this)


          if (cts) this.ui.cts.show().text('| Counts: '+(cts/1000).toFixed(0)+'k')
          else this.ui.cts.hide()
          

          options.colors = utils.getColors(d.length)

          this._data = d
          console.log('plot data', d)

          // app.status({ message: '<i class="fa fa-cog fa-spin"></i> Plotting' })
          this.plot = $.plot(this.$el.find('figure'), d, options)
          // app.status({ message: 'Plotted', timeout: 3000 })
      },
        
      onDestroy: function() {
          this.model.stop()
          if (this.plot) this.plot.shutdown()
      }
      
  })       
       
})