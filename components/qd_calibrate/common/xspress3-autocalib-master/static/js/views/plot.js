define(['marionette',
        'models/fft',
        'views/modal',
        'views/fftview',
        'utils',
        'plotly',
], function(Marionette, FFT, ModalView, FFTView, utils, Plotly) {
       

    var CardItemView = Marionette.ItemView.extend({
        template: _.template('<input type="checkbox" name="select" />: <%-card%>'),
        tagName: 'span',

        ui: {
            sel: 'input[name="select"]'
        },

        events: {
            'change @ui.sel': 'updateSelection'
        },

        onRender: function() {
            this.showSelection()
        },

        showSelection: function() {
            this.ui.sel.prop('checked', this.model.get('isSelected'))
        },

        updateSelection: function() {
            this.model.set('isSelected', this.ui.sel.is(':checked'))
        }
    })


    var CardsCollectionView = Marionette.CollectionView.extend({
        childView: CardItemView,
        tagName: 'span',
    })


  return Marionette.LayoutView.extend({
      template: _.template('<figure></figure><figcaption>Page: <a href="#" class="prevpage button"><i class="fa fa-minus"></i></a> <input type="range" name="start" value="0" min="0" max="512" /> <a href="#" class="nextpage button"><i class="fa fa-plus"></i></a> <span class="startno">0</span> Size:<input type="range" name="length" value="1" min="1" max="16" /> <span class="lengthno">1</span> Resets: <span class="resetcount">-</span> <a href="#" class="prevreset button"><i class="fa fa-minus"></i></a> <a href="#" class="nextreset button"><i class="fa fa-plus"></i></a> Thresh: <input type="text" name="reset_thresh" value="-500" /> Cards: <span class="cards"></span> | <span class="cursor"></span> <a class="button fft" href=""><i class="fa fa-calculator"></i> <span>Calculate FFT</span></a></figcaption>'),

      regions: {
          rcards: '.cards'
      },

      events: {
          'change @ui.len': 'updateStreams',
          'change @ui.sta': 'updateStreams',
          'click @ui.fft': 'showFFT',
          'click a.nextreset': 'nextReset',
          'click a.prevreset': 'prevReset',
          'click a.prevpage': 'prevPage',
          'click a.nextpage': 'nextPage',
          'change @ui.rt': 'updateStreams',
      },

      ui: {
          len: 'input[name=length]',
          sta: 'input[name=start]',
          lenno: '.lengthno',
          stano: '.startno',
          cur: '.cursor',
          fft: 'a.fft',
          rc: '.resetcount',
          rt: 'input[name=reset_thresh]',
      },

      nextPage: function(e) {
          e.preventDefault()
          this.ui.sta.val(parseInt(this.ui.sta.val())+1).trigger('change')
      },

      prevPage: function(e) {
          e.preventDefault()
          this.ui.sta.val(parseInt(this.ui.sta.val())-1).trigger('change')
      },


      showFFT: function(e) {
          e.preventDefault()

          var fft = new FFT()
          fft.fetch({
              data: { stream: 0 },
              success: function() {
                  app.dialog.show(new ModalView({ 
                    title: 'Data FFT', 
                    view: new FFTView({ model: fft, fixed: true }),
                }))
              }
          })
      },


      cursor: function(data) {
          if (!data) return
          _.each(data.points, function(d) {
              this.ui.cur.html('x: '+d.x.toFixed(1) + ' y: '+d.y.toFixed(1))
          }, this)

          return false
      },
                                    
      initialize: function(options) {
          this.watch = true
          this.streams = options.streams
          this.listenTo(this.streams, 'sync', this.dataChanged)
          this.listenTo(app,'advance:mode', this.setHeight, this)

          this.streams.queryParams.length = this.getLength.bind(this)
          this.streams.queryParams.start = this.getStart.bind(this)
          this.streams.queryParams.reset_thresh = this.getResetThresh.bind(this)

          this.lastReset = null

          this.cards = new Backbone.Collection()
          this.listenTo(this.cards, 'change:isSelected', this.draw)
          console.log('card coll', this.cards)

          this.listenTo(app, 'advance:mode', this.resize)
      },

      resize: function() {
          this.setHeight()
          Plotly.Plots.resize(this.$el.find('figure')[0])
      },

      updateStreams: function(e) {
          this.ui.lenno.text(this.ui.len.val())
          this.ui.stano.text(this.ui.sta.val())
          this.streams.fetch()
      },

      getLength: function() {
          return this.ui.len.val() * 16384/2
      },

      getStart: function() {
          return this.ui.sta.val() * this.getLength()
      },

      getResetThresh: function() {
          return this.ui.rt.val()
      },

      syncCards: function() {
          var cards = _.unique(this.streams.pluck('card'))
          var ctmp = []
          _.each(cards, function(c) {
              var e = this.cards.findWhere({ card: c })
              if (e) {
                  var sel = e.get('isSelected')
              } else {
                  var sel = true
              }

              ctmp.push({ card: c, isSelected: sel })
          }, this)

          this.cards.reset(ctmp)
      },

      dataChanged: function(e) {
          console.log('data changed', this.watch)
          this.syncCards()
          if (this.watch) {
              this.draw()
          }
      },

      setWatch: function(options) {
          this.watch = options.value
          if (options.refresh) this.draw()
      },
      
      
      setHeight: function() {
          this.$el.find('figure').height(this.$el.closest('section').height()-20)
      },

      onShow: function() {
          console.log('rendering')
          this.setHeight()
          this.streams.fetch()
          this.rcards.show(new CardsCollectionView({ collection: this.cards }))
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

      nextReset: function(e) {
          e.preventDefault()

          var cur = this.resets.indexOf(this.lastReset)
          if (cur == -1) cur = 0
          var next = null
          if ((cur+1) > this.resets.length-1) next = 0
          else next = cur + 1

          this.lastReset = this.resets[next]
          this.fetchReset()
      },


      prevReset: function(e) {
          e.preventDefault()

          var cur = this.resets.indexOf(this.lastReset)
          if (cur == -1) cur = 0
          var next = null
          if ((cur-1) < 0) next = this.resets.length-1
          else next = cur - 1

          this.lastReset = this.resets[next]
          this.fetchReset()
      },    

      fetchReset: function() {
          this.ui.sta.val(Math.floor(this.lastReset/this.getLength()))
          this.ui.stano.text(this.ui.sta.val())
          this.streams.fetch()
      }, 

      populateResets: function() {
          var resets = []
          this.streams.each(function(st,i) {
              if (st.get('label').indexOf('ADC') > -1) {
                  resets = st.get('resets')
              }
          })

          this.resets = resets
          // this.lastReset = null

          this.ui.rc.html(this.resets.length)
      },


      draw: function() {
          this.populateResets()
          if (this.streams.length) this.ui.sta.attr('max', this.streams.at(0).get('num_t')/this.getLength())

          var d = []
          var dg = []
          var str = 0
          var dig = false

          var cards = this.cards.where({ isSelected: true })
          _.each(cards, function(card) {
              var c = card.get('card')
              var streams = this.streams.where({ card: c })
              var coff = streams.length*c

              console.log('card', c, streams.length, streams)

              var mdig = 0
              _.each(streams, function(st,i) {
                  if (st.get('type') == 4) {
                      if (st.get('label') == '5 bit digital') {
                          dig = 3
                          dst = 5
                      } else if (st.get('label') == '4 bit digital') {
                          dig = 4
                          dst = 4

                      // typo in libx3...
                      } else if (st.get('label') == '2 bit digial') {
                          dig = 7
                          dst = 2
                      } else {
                          dig = 5
                          dst = 3
                      }
                      // dig = st.get('label') == '5 bit digital' ? 3 : 5
                      // dst = st.get('label') == '5 bit digital' ? 5 : 3

                      var offs = (Math.min(dig, streams.length-1)*dst)*c + (mdig*dig*dst)

                      _.each(_.range(Math.min(dig, streams.length-1)), function(sid) {
                          _.each(_.range(dst), function(did) {
                              dg.push({ 
                                  yaxis: 'y2', 
                                  name: 'Card: ' + st.get('card') + 'Stream: ' +(sid+1)+' Digital: '+did, 
                                  showlegend: false,
                                  y: _.map(st.get('data'), function(v) { return ( v & (1 << (sid*dst)+did) ) ? (sid*dst)+did+0.5+offs : (sid*dst)+did+offs }),
                                  x: _.range(this.getStart(),this.getStart()+st.get('data').length), 
                                  did: did,
                                  legendgroup: sid+coff+(mdig*dig)
                              })
                          }, this)
                      }, this)

                      mdig++

                  } else {
                      var s = []
                      _.each(st.get('data'), function(v,i) {
                          s.push([i,v])
                      })

                      d.push({ 
                        name: 'Card: ' + st.get('card') + ' Channel: ' + st.get('channel') + ' - ' +st.get('label'), 
                        y: st.get('data'),
                        x: _.range(this.getStart(),this.getStart()+st.get('data').length),
                        type: 'scatter',
                        legendgroup: st.get('sid')+coff
                      })
                      str++
                  }
              }, this)

          }, this)

          if (dig) {
              var scols = utils.getColors(this.streams.length-1)
              // utils.shuffle(scols)
              _.each(dg, function(s,i) {
                  s.line = { color: utils.shadeColor(scols[s.legendgroup], 0.35+(s.did*0.1)), width: 1 }
              })

              _.each(d, function(s,i) {
                  s.line = { color: scols[s.legendgroup], width: 1 }
              })

          } else {
              var scols = utils.getColors(d.length)
              _.each(d, function(s,i) {
                  s.line = { color: scols[i], width: 1 }
              })
          }


          this._data = dg.concat(d)
          console.log('plot data', d)

          var layout = {
              hovermode: 'closest',
              // hovermode: false,
              paper_bgcolor: 'rgba(0,0,0,0)',
              plot_bgcolor: 'rgba(0,0,0,0)',
              showlegend: true,
              legend: {
                  x: 0.78,
                  y: 1,
                  font: {
                      size: 10,
                  }
              },
              xaxis: {
                  title: 'Ticks (12.5ns)',
                  titlefont: {
                      size: 12
                  },
                  zeroline: false,
                  tickfont: {
                    size: 10,
                    color: '#444'
                  },
                  showgrid: false,
              },
              yaxis: {
                  title: 'ADC Codes',
                  titlefont: {
                      size: 12
                  },
                  autorange: true,
                  zeroline: false,
                  tickfont: {
                    size: 10,
                    color: '#444'
                  },
                  showgrid: false,
              },
              yaxis2: {
                  overlaying: 'y',
                  side: 'right',
                  showticklabels: false,
                  zeroline: false,
                  showgrid: false,
                  fixedrange: true,
              },
              margin: { 
                t: 10, l: 40, b: 30, r: 10
              },
          }

          this.plot = Plotly.newPlot(this.$el.find('figure')[0], this._data, layout, {displayModeBar: false});
          this.listenTo(this.$el.find('figure')[0], 'plotly_hover', this.cursor.bind(this))
      },
        
      onDestroy: function() {
          // this.model.stop()
          if (this.plot) this.plot.shutdown()
      }
      
  })       
       
})